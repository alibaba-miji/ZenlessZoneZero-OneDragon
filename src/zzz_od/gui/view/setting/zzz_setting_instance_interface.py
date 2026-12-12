from qfluentwidgets import FluentIcon

from one_dragon.base.config.game_account_config import ClientTypeEnum
from one_dragon_qt.view.setting.setting_instance_interface import SettingInstanceInterface
from one_dragon_qt.widgets.setting_card.combo_box_setting_card import ComboBoxSettingCard
from zzz_od.context.zzz_context import ZContext


class ZSettingInstanceInterface(SettingInstanceInterface):

    def __init__(self, ctx: ZContext, parent=None):
        super().__init__(ctx=ctx, parent=parent)

    def _get_instanceSettings_group(self):
        group = super()._get_instanceSettings_group()
        if self.ctx.fixed_cloud_client:
            self.game_path_opt.hide()
        else:
            self.client_type_opt = ComboBoxSettingCard(
                icon=FluentIcon.GAME, title='客户端类型', options_enum=ClientTypeEnum,
            )
            self.client_type_opt.value_changed.connect(self._change_client_type)
            group.addSettingCard(self.client_type_opt)
        return group

    def init_game_account_config(self) -> None:
        super().init_game_account_config()
        if not self.ctx.fixed_cloud_client:
            self.client_type_opt.setValue(self.ctx.game_account_config.client_type, emit_signal=False)

    def _change_client_type(self, _index: int, value: str) -> None:
        cfg = self.ctx.game_account_config
        if value == cfg.client_type:
            return
        if not self.ctx.run_context.is_context_stop:
            self.client_type_opt.setValue(cfg.client_type, emit_signal=False)
            return
        cfg.client_type = value
        self.game_path_opt.setContent(cfg.game_path)
        self.ctx.init_controller()
