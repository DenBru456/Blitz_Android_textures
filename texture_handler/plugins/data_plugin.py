from pathlib import Path
from typing import TYPE_CHECKING
import os
from core.plugin_base import BasePlugin
from core.formats import ARGB_8888_ID, ABGR_8888_ID, BGRA_8888_ID, RGBA_8888_ID

if TYPE_CHECKING:
    from core.engine import TextureEngine


class DataPlugin(BasePlugin):
    def get_name(self) -> str:
        return "Data (PBR)"

    def get_id(self) -> str:
        return "data"

    def process(self, engine: 'TextureEngine', file_path: Path, dest_dir: Path, srgb_temp_dir: Path) -> None:
        engine.log.emit(f"[DATA-PBR] Processing {file_path.name}")

        out_base = engine.get_output_base(file_path, dest_dir)
        
        api_info_original = engine.get_api_info(file_path)
        
        safe_input_file = engine.preprocess_input_for_pvrt(file_path, 'linear', srgb_temp_dir)
        if not safe_input_file:
            return

        effective_mode = engine.config.data_channel_mode
        if effective_mode == 'Auto':
            engine.log.emit("[INFO] Auto-detecting data channel mode...")
            
            if engine.config.data_auto_advanced_enabled:
                engine.log.emit("[INFO] Using Advanced (format-based) detection rules.")
                
                source_format = "unknown"
                if api_info_original:
                    pvr_name_lower = api_info_original.pvr_format_name.lower()
                    if api_info_original.pvr_format_id in [ARGB_8888_ID, ABGR_8888_ID, BGRA_8888_ID, RGBA_8888_ID]:
                        source_format = "rgba8"
                    elif 'bc3' in pvr_name_lower or 'dxt5' in pvr_name_lower:
                        source_format = "bc3"
                    elif 'bc1' in pvr_name_lower or 'dxt1' in pvr_name_lower:
                        source_format = "bc1"

                engine.log.emit(f"[INFO] Detected source format as: {source_format.upper()}")

                # Get the mapping rule from settings
                mapping_str = ""
                if source_format == "bc3": mapping_str = engine.config.data_advanced_bc3_map
                elif source_format == "bc1": mapping_str = engine.config.data_advanced_bc1_map
                elif source_format == "rgba8": mapping_str = engine.config.data_advanced_rgba8_map
                else: mapping_str = engine.config.data_advanced_unknown_map

                # If the format is RGBA8 and the rule is "RGBA", trigger special analysis.
                if source_format == "rgba8" and mapping_str == "RGBA":
                    engine.log.emit("[INFO] RGBA8 with 'RGBA' rule selected. Performing pixel analysis.")
                    analysis = engine.get_channel_analysis(safe_input_file)
                    if analysis:
                        is_r_active = not analysis.get('r', True)
                        is_g_active = not analysis.get('g', True)
                        # B is ignored for these formats
                        is_a_active = not analysis.get('a', True)

                        engine.log.emit(f"[INFO] Channel analysis: R={'Variable' if is_r_active else 'Constant'}, G={'Variable' if is_g_active else 'Constant'}, A={'Variable' if is_a_active else 'Constant'}")
                        
                        # --- CORRECTED LOGIC as per your request ---
                        if is_a_active: # If Alpha has data, it's always AAAG
                            detected_mode = 'AAAG'
                        elif is_g_active and not is_r_active: # If ONLY Green has data, it's AAAG
                            engine.log.emit("[INFO] Only Green and/or Alpha channel has data. Treating as AAAG (G->A).")
                            detected_mode = 'AAAG'
                        elif is_r_active: # If Red has data (with or without Green), it's RRRG
                             detected_mode = 'RRRG'
                        else:
                            engine.log.emit("[WARNING] No variable data found in R, G, or A channels. Defaulting to RRRG.")
                            detected_mode = 'RRRG'
                        
                        effective_mode = detected_mode
                    else:
                        engine.log.emit("[WARNING] Channel analysis failed for RGBA8. Defaulting to RRRG.")
                        effective_mode = 'RRRG'
                    engine.log.emit(f"[INFO] Auto-detected mode (pixel analysis): {effective_mode}")

                else:
                    # Use the direct mapping for all other cases
                    mode_map = {"GA": "AAAG", "RG": "RRRG", "BR": "RRRG", "RGBA": "RRRG"}
                    effective_mode = mode_map.get(mapping_str, "RRRG")
                    engine.log.emit(f"[INFO] Format rule '{mapping_str}' maps to mode: {effective_mode}")

            else: # This is the original, non-advanced pixel analysis
                analysis = engine.get_channel_analysis(safe_input_file)
                if analysis:
                    is_r_active = not analysis.get('r', True)
                    is_g_active = not analysis.get('g', True)
                    is_b_active = not analysis.get('b', True)
                    is_a_active = not analysis.get('a', True)

                    engine.log.emit(f"[INFO] Channel analysis: R={'Variable' if is_r_active else 'Constant'}, G={'Variable' if is_g_active else 'Constant'}, B={'Variable' if is_b_active else 'Constant'}, A={'Variable' if is_a_active else 'Constant'}")
                    
                    # --- CORRECTED LOGIC ALSO APPLIED HERE ---
                    detected_mode = None
                    if is_a_active: # Alpha channel is the primary indicator for AAAG
                        detected_mode = 'AAAG'
                    elif is_g_active and not is_r_active and not is_b_active: # ONLY green indicates AAAG
                        detected_mode = 'AAAG'
                    elif is_r_active: # Any red activity indicates RRRG
                        detected_mode = 'RRRG'
                    elif is_b_active: # Any blue activity indicates RRRG
                        detected_mode = 'RRRG'
                    elif is_g_active: # Green as a fallback if others are constant
                        detected_mode = 'AAAG'

                    if detected_mode is None:
                        engine.log.emit("[WARNING] No variable data found. Defaulting to RRRG.")
                        detected_mode = 'RRRG'
                    
                    effective_mode = detected_mode
                else:
                    engine.log.emit("[WARNING] Channel analysis failed. Defaulting to RRRG.")
                    effective_mode = 'RRRG'
                
                engine.log.emit(f"[INFO] Auto-detected mode (pixel analysis): {effective_mode}")

        cmd = [
            engine.tools.PVRTEXTOOL_CLI_PATH, "-shh"
        ]
        
        if engine.config.enable_job_control:
            job_count = engine.config.num_jobs
            if job_count == 0: # Auto
                job_count = os.cpu_count() or 1
            cmd.extend(["-j", str(job_count)])

        input_filename = safe_input_file.name
        
        if effective_mode == "AAAG":
            swizzle = ["-red",f"{input_filename},a","-green",f"{input_filename},a","-blue",f"{input_filename},a","-alpha",f"{input_filename},g"] 
        else: # RRRG is the final default
            swizzle = ["-red",f"{input_filename},r","-green",f"{input_filename},r","-blue",f"{input_filename},r","-alpha",f"{input_filename},g"]
        
        cmd.extend(swizzle)
        
        block_size = engine.get_astc_block_size('data')
        cmd.extend(["-f", f"astc_{block_size},ubn,lrgb", "-q", engine.config.astc_quality])
        
        engine.save_pvr(safe_input_file, cmd, out_base, out_ext=".pvr")