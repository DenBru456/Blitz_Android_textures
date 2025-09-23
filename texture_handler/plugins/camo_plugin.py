from pathlib import Path
import os
from typing import Optional, TYPE_CHECKING

from core.plugin_base import BasePlugin
from core.formats import A8_FORMAT, L8_FORMAT

if TYPE_CHECKING:
    from core.engine import TextureEngine

class CamoPlugin(BasePlugin):
    def get_name(self) -> str:
        return "Camo"

    def get_id(self) -> str:
        return "camo"

    def process(self, engine: 'TextureEngine', file_path: Path, dest_dir: Path, srgb_temp_dir: Path) -> None:
        engine.log.emit(f"[CAMO] Processing {file_path.name}")
        
        out_base = engine.get_output_base(file_path, dest_dir)

        api_info = engine.get_api_info(file_path)
        pixel_format = api_info.pvr_format_id if api_info else None

        safe_input_file = engine.preprocess_input_for_pvrt(file_path, 'linear', srgb_temp_dir)
        if not safe_input_file:
            return # Preprocessing failed

        # Special case for L8 textures
        if pixel_format == L8_FORMAT:
            engine.log.emit("[CAMO] Processing L8 texture with 2-step conversion.")
            temp_pvr_path = None
            try:
                temp_pvr_path = srgb_temp_dir / (safe_input_file.stem + "_intermediate.pvr")
                block_size = engine.get_astc_block_size('camo')
                quality = engine.config.astc_quality
                cmd1 = [engine.tools.PVRTEXTOOL_CLI_PATH, "-shh", "-i", safe_input_file, "-f", f"astc_{block_size},ubn,lrgb", "-q", quality, "-o", temp_pvr_path]
                if not engine.run_command(cmd1):
                    engine.log.emit(f"[ERROR] L8 to temp ASTC conversion failed for {safe_input_file.name}.")
                    return

                temp_name_str = temp_pvr_path.name
                final_cmd = [engine.tools.PVRTEXTOOL_CLI_PATH, "-shh"]
                if engine.config.enable_job_control:
                    job_count = engine.config.num_jobs
                    if job_count == 0: # Auto
                        job_count = os.cpu_count() or 1
                    final_cmd.extend(["-j", str(job_count)])

                final_cmd.extend(["-red", f"{temp_name_str},g", "-green", f"{temp_name_str},g", "-blue", f"{temp_name_str},g"])
                if engine.config.camo_mode == "Blitz":
                    final_cmd.extend(["-alpha", f"{temp_name_str},g", "-f", "A8"])
                else:
                    final_cmd.extend(["-alpha", f"{temp_name_str},g", "-f", f"astc_{block_size},ubn,lrgb", "-q", quality])
                
                engine.save_pvr(temp_pvr_path, final_cmd, out_base, out_ext=".pvr")

            finally:
                if temp_pvr_path and temp_pvr_path.exists():
                    temp_pvr_path.unlink()
            return

        # Standard camo processing
        cmd = [engine.tools.PVRTEXTOOL_CLI_PATH, "-shh"]
        if engine.config.enable_job_control:
            job_count = engine.config.num_jobs
            if job_count == 0: # Auto
                job_count = os.cpu_count() or 1
            cmd.extend(["-j", str(job_count)])

        input_filename = safe_input_file.name
        if engine.config.camo_mode == "Blitz":
            if (pixel_format == A8_FORMAT):
                cmd.extend(["-f", "A8"])
            else:
                cmd.extend(["-alpha", f"{input_filename},g", "-f", "A8"])
        else:
            block_size = engine.get_astc_block_size('camo')
            source_channel = 'a' if pixel_format == A8_FORMAT else 'g'
            cmd.extend([
                "-red", f"{input_filename},{source_channel}", 
                "-green", f"{input_filename},{source_channel}", 
                "-blue", f"{input_filename},{source_channel}", 
                "-alpha", f"{input_filename},{source_channel}"
            ])
            cmd.extend(["-f", f"astc_{block_size},ubn,lrgb", "-q", engine.config.astc_quality])
        
        engine.save_pvr(safe_input_file, cmd, out_base, out_ext=".pvr")