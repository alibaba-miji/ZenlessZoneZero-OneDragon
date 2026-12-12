"""保持原来的应用发现路径和后端运行槽，分开处理窗口可见性与云会话状态。"""

from functools import cached_property

import HIServices
import numpy as np

from one_dragon.base.config.game_account_config import GameRegionEnum
from one_dragon.base.config.one_dragon_config import InstanceRun
from one_dragon.base.cv_process.cv_service import CvService
from one_dragon.base.cv_process.steps import (
    CvStepFilterByArea,
    CvStepFilterByAspectRatio,
    CvStepFilterByHSV,
)
from one_dragon.base.operation.application.application_run_context import (
    ApplicationRunContextStateEventEnum,
)
from zzz_od.context.zzz_context import ZContext
from zzz_od.macos.enter import (
    ENTRY_ACTIONS,
    cloud_entry,
    load_cloud_screens,
    session_screen,
)


class CloudCvService(CvService):
    @staticmethod
    def is_colorful(image: np.ndarray) -> bool:
        """云流暗部有轻微偏色，选中标签有大面积肉眼可见的 RGB 色差。"""
        if image is None or not image.size or image.ndim != 3 or image.shape[2] != 3:
            return False
        return bool(np.mean(np.ptp(image, axis=2) > 45) > 0.1)

    def load_pipeline(self, name):
        pipeline = super().load_pipeline(name)
        if pipeline is not None and name == '电量检测':
            # 云流的白字有彩色边缘。保留原有裁剪、OCR 和数字解析，直接读原图。
            pipeline.steps = [
                step
                for step in pipeline.steps
                if not isinstance(step, CvStepFilterByHSV)
            ]
        if pipeline is not None and name == '调查战略无等级圈圈':
            # 云画面的暗色圆心直径约 60 px，边缘混色后有效面积约 2500 px²。
            # 保留上游色域和面积上界，同时用圆的外接框排除卡片的横边。
            for index, step in enumerate(pipeline.steps):
                if isinstance(step, CvStepFilterByArea):
                    step.params['min_area'] = min(step.params['min_area'], 2300)
                    shape = CvStepFilterByAspectRatio()
                    shape.params.update(min_ratio=0.9, max_ratio=1.1)
                    pipeline.steps.insert(index, shape)
                    break
        return pipeline


class MacCloudContext(ZContext):
    cloud_entry = staticmethod(cloud_entry)

    @cached_property
    def cv_service(self):
        return CloudCvService(self)

    def _load_plugin_screens(self):
        super()._load_plugin_screens()
        load_cloud_screens(self.screen_loader)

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
        self.controller.validate_account = self.check_cloud_account

    def check_cloud_account(self):
        cfg = self.one_dragon_config
        active = cfg.current_active_instance
        would_switch = cfg.instance_run == InstanceRun.ALL.value.value and any(
            active is None or instance.idx != active.idx
            for instance in cfg.instance_list_in_od
        )
        if (
            self.game_account_config.game_region != GameRegionEnum.CN.value.value
            or cfg.current_instance_force_login
            or would_switch
        ):
            raise RuntimeError(
                '云客户端只支持单个已登录国服账号，请关闭强制登录和多账号轮换'
            )
