"""保持原来的应用发现路径和后端运行槽，分开处理窗口可见性与云会话状态。"""

from functools import cached_property

import HIServices

from one_dragon.base.operation.application.application_run_context import (
    ApplicationRunContextStateEventEnum,
)
from zzz_od.context.zzz_context import ZContext
from zzz_od.macos.enter import (
    ENTRY_ACTIONS,
    session_screen,
)
from zzz_od.macos.screens import CloudCvService, CloudScreenContext


class MacCloudContext(ZContext):
    def __init__(self):
        super().__init__()
        self.screen_loader = CloudScreenContext(super()._load_plugin_screens)

    @cached_property
    def cv_service(self):
        return CloudCvService(self)

    def _load_plugin_screens(self):
        """CloudScreenContext 已在磁盘重载时按原优先级加载插件画面。"""

    def init_others(self):
        # pynput 的键鼠监听在各自线程首次访问同一个 PyObjC 延迟符号会竞争。
        HIServices.AXIsProcessTrusted()
        # 本地服务不需要联网遥测。停止与暂停时需释放动作持有的按键。
        for event in (
            ApplicationRunContextStateEventEnum.STOP,
            ApplicationRunContextStateEventEnum.PAUSE,
        ):
            self.run_context.event_bus.listen_event(event, self._release_inputs)

    def _release_inputs(self, _event):
        self.controller.btn_controller.reset()

    def reload_instance_config(self):
        super().reload_instance_config()
        if self.controller is not None:
            self.controller.sync_game_config(self.game_config)

    @property
    def is_game_window_ready(self) -> bool:
        if not super().is_game_window_ready:
            return False
        if not self.controller.check_session:
            return True
        image = self.controller.get_screenshot()
        if image is None:
            return False
        # 刚打开的标题与未知遮挡画面都不能直接交给日常应用操作。
        found = session_screen(self, image)
        if not found or found == '打开游戏' or found in ENTRY_ACTIONS:
            return False
        self.controller.check_session = False
        return True

    def init_controller(self):
        super().init_controller()
        if self.controller is None:
            raise RuntimeError('请使用国服 PC 配置运行云游戏')
