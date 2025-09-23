import pkgutil
import importlib
from typing import Dict, List, Callable
from .plugin_base import BasePlugin
import plugins

class PluginManager:
    """Discovers, loads, and manages all available texture processing plugins."""

    def __init__(self, log_function: Callable[[str], None]):
        self.log = log_function
        self.plugins: Dict[str, BasePlugin] = {}
        self._load_plugins()

    def _load_plugins(self):
        """Dynamically loads all plugins from the 'plugins' package."""
        self.log(f"[INFO] Loading plugins from: {plugins.__path__[0]}")
        for _, name, _ in pkgutil.iter_modules(plugins.__path__):
            try:
                module = importlib.import_module(f'plugins.{name}')
                for item_name in dir(module):
                    item = getattr(module, item_name)
                    if isinstance(item, type) and issubclass(item, BasePlugin) and item is not BasePlugin:
                        instance = item()
                        plugin_id = instance.get_id()
                        if plugin_id in self.plugins:
                            self.log(f"[WARNING] Duplicate plugin ID '{plugin_id}' found. Overwriting.")
                        self.plugins[plugin_id] = instance
                        self.log(f"[INFO] Loaded plugin: '{instance.get_name()}'")
            except Exception as e:
                self.log(f"[ERROR] Failed to load plugin '{name}': {e}")

    def get_plugin(self, plugin_id: str) -> BasePlugin:
        """Retrieves a loaded plugin by its ID."""
        return self.plugins.get(plugin_id)

    def get_all_plugins(self) -> List[BasePlugin]:
        """Returns a list of all loaded plugin instances."""
        return list(self.plugins.values())