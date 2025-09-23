from pathlib import Path
from typing import TYPE_CHECKING
import os
from core.plugin_base import BasePlugin

if TYPE_CHECKING:
    from core.engine import TextureEngine

class DataOldPlugin(BasePlugin):
    def get_name(self) -> str:
        return "Data (old)"

    def get_id(self) -> str:
        return "data_old"

    def process(self, engine: 'TextureEngine', file_path: Path, dest_dir: Path, srgb_temp_dir: Path) -> None:
        engine.log.emit(f"[DATA-OLD] Processing {file_path.name}")
        
        out_base = engine.get_output_base(file_path, dest_dir)

        safe_input_file = engine.preprocess_input_for_pvrt(file_path, 'linear', srgb_temp_dir)
        if not safe_input_file:
            return
        
        block_size = engine.get_astc_block_size('data_old')
        cmd = [
            engine.tools.PVRTEXTOOL_CLI_PATH, "-shh",
        ]

        if engine.config.enable_job_control:
            job_count = engine.config.num_jobs
            if job_count == 0: # Auto
                job_count = os.cpu_count() or 1
            cmd.extend(["-j", str(job_count)])

        cmd.extend([
            "-f", f"astc_{block_size},ubn,lrgb",
            "-q", engine.config.astc_quality
        ])
        
        engine.save_pvr(safe_input_file, cmd, out_base, out_ext=".pvr")