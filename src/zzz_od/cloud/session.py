"""已登录云客户端的入场分支。复用 EnterGame 的截图、重试计数和停止处理。"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from one_dragon.base.config.game_account_config import GameRegionEnum
from one_dragon.base.config.one_dragon_config import InstanceRun
from one_dragon.base.screen import screen_utils
from zzz_od.hollow_zero.event.hollow_event_utils import check_in_hollow
from zzz_od.operation.compendium.close_compendium import try_close_compendium

if TYPE_CHECKING:
    from one_dragon.base.operation.operation_round_result import OperationRoundResult
    from zzz_od.context.zzz_context import ZContext
    from zzz_od.operation.back_to_normal_world import BackToNormalWorld
    from zzz_od.operation.enter_game.enter_game import EnterGame

HOME = '云绝区零-首页'
IDLE = '云绝区零-闲置断开'
DAILY_GIFT = '云绝区零-每日登录赠送'
MONTHLY = '打开游戏-月卡到账'
ENTRY_ACTIONS = {
    HOME: '开始游戏',
    IDLE: '退出游戏',
    DAILY_GIFT: '关闭赠送提示',
    MONTHLY: '今日到账',
}
WORLD = ('大世界-普通', '大世界-勘域')
IN_GAME_PANELS = (
    '云绝区零-代理人加入队伍',
    '云绝区零-式舆挑战结果',
    '云绝区零-式舆防线准备',
)
ENTRY_SCREENS = [*ENTRY_ACTIONS, *WORLD, '菜单', *IN_GAME_PANELS]


def session_screen(ctx, image):
    """优先判定云端入口和大世界，其他游戏内页面使用项目已有标志。"""
    page = screen_utils.get_match_screen_name(
        ctx, image, screen_name_list=ENTRY_SCREENS
    )
    if page:
        return page
    if (
        screen_utils.find_area(ctx, image, '战斗画面', '按键-普通攻击')
        == screen_utils.FindAreaResultEnum.TRUE
    ):
        return '战斗画面'
    if check_in_hollow(ctx, image):
        return '零号空洞-事件'
    return screen_utils.get_match_screen_name(ctx, image)


class CloudClientWindow(Protocol):
    """由云客户端驱动实现。截图、游戏键鼠沿用项目已有控制器。"""

    def open(self) -> None:
        """打开已配置的云客户端。"""
        ...

    def recover_entry_focus(self) -> bool:
        """无画面时尝试找回已打开的游戏窗口，确实恢复焦点才返回 True。"""
        ...


class CloudGameSession:
    """国服云客户端的拉起、单账号约束、入场和返回操作。"""

    account_switch_error = '云客户端仅支持当前已登录账号'

    def __init__(self, ctx: ZContext, window: CloudClientWindow):
        self.ctx = ctx
        self.window = window
        self._ready = False

    def prepare_run(self) -> None:
        """每轮任务先核对当前实例，再从新画面确认入场。"""
        self.validate_account()
        self._ready = False

    def is_ready(self) -> bool:
        """调用方已确认窗口存在；大厅和未知遮挡仍须经过入场操作。"""
        if self._ready:
            return True
        frame = self.ctx.controller.get_screenshot()
        if frame is not None:
            page = session_screen(self.ctx, frame)
            self._ready = bool(page and page != '打开游戏' and page not in ENTRY_ACTIONS)
        return self._ready

    def open(self) -> None:
        self._ready = False
        self.window.open()

    def validate_account(self) -> None:
        cfg = self.ctx.one_dragon_config
        active = cfg.current_active_instance
        would_switch = cfg.instance_run == InstanceRun.ALL.value.value and any(
            active is None or instance.idx != active.idx
            for instance in cfg.instance_list_in_od
        )
        if (
            self.ctx.game_account_config.game_region != GameRegionEnum.CN.value.value
            or cfg.current_instance_force_login
            or would_switch
        ):
            raise RuntimeError(
                '云客户端只支持单个已登录国服账号，请关闭强制登录和多账号轮换'
            )

    def recover_to_world(self, op: BackToNormalWorld, screen: str | None) -> OperationRoundResult | None:
        if screen != '迷失之地-战斗失败':
            return None
        result = op.round_by_find_and_click_area(op.last_screenshot, screen, '按钮-撤退')
        return op.round_retry(result.status, wait=1)

    def enter(self, op: EnterGame) -> OperationRoundResult:
        """点击已识别的会话入口，进入后由大世界标志确认完成。"""
        if op.force_login:
            return op.round_fail('请使用云客户端当前已登录账号')
        if op.operation_usage_time > 300:
            return op.round_fail('云游戏入场超时，请检查排队、网络或登录提示')
        if op.last_screenshot is None:
            if self.window.recover_entry_focus():
                return op.round_retry('切回云客户端，等待窗口画面', wait=1)
            return op.round_retry('云游戏窗口不可见或没有有效画面', wait=1)
        previous = op.ctx.screen_loader.current_screen_name
        current = op.check_and_update_current_screen(screen_name_list=ENTRY_SCREENS)
        if current in WORLD or current in IN_GAME_PANELS:
            self._ready = True
            return op.round_success(current)
        if current in ENTRY_ACTIONS:
            if current == previous and op.node_clicked:
                return op.round_retry('等待云客户端切换画面', wait=1)
            result = op.round_by_find_and_click_area(
                screen_name=current, area_name=ENTRY_ACTIONS[current]
            )
            if not result.is_success:
                return result
            # 去向以新的截图为准。保留刚操作的来源画面，防止转场期间二次点击。
            op.ctx.screen_loader.update_current_screen_name(current)
            if current in (HOME, IDLE):
                op.after_first_enter_click = current == HOME
            return op.round_wait(ENTRY_ACTIONS[current], wait=2)

        # 复用标题页的状态识别，不走本地客户端的登出、换号和凭据输入节点。
        status, _ = op.check_enter_click_status_text(
            op.last_screenshot, include_enter_click=True
        )
        if status == '点击进入游戏':
            result = op.round_by_find_and_click_area(
                screen_name='打开游戏', area_name=status
            )
            if not result.is_success:
                return result
            op.after_first_enter_click = True
            return op.round_wait('等待进入大世界', wait=3)
        if status:
            return op.round_wait(status, wait=2)
        # 已经在游戏内时，先识别手册的多个标签或当前页面的返回按钮。
        if current == '菜单' or not op.after_first_enter_click:
            page = current or session_screen(op.ctx, op.last_screenshot)
            if page in ('战斗画面', '零号空洞-事件'):
                self._ready = True
                return op.round_success(page)
            if page and page != '打开游戏' and page not in ENTRY_ACTIONS:
                for name in ('按钮-返回', '返回'):
                    area = op.ctx.screen_loader.get_area(page, name)
                    if area and area.can_match:
                        result = op.round_by_find_and_click_area(
                            screen_name=page, area_name=name
                        )
                        return (
                            op.round_wait('等待返回大世界', wait=1)
                            if result.is_success
                            else result
                        )
            result = op.round_by_find_and_click_area(
                screen_name='画面-通用', area_name='返回'
            )
            if result.is_success:
                return op.round_wait('等待返回大世界', wait=1)
            result = try_close_compendium(op, op.last_screenshot)
            if result is not None:
                return (
                    op.round_wait('关闭快捷手册', wait=1) if result.is_success else result
                )
        return op.round_retry('等待云游戏画面，遇到登录、付费或确认提示请手动处理', wait=2)
