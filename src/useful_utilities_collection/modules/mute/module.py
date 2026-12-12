from useful_utilities_collection.core.module_registry import ModuleDefinition
from useful_utilities_collection.modules.mute.page import MutePage


def create_module() -> ModuleDefinition:
    return ModuleDefinition(
        module_id="mute",
        title="Microphone Mute",
        page_factory=lambda context: MutePage(context),
    )