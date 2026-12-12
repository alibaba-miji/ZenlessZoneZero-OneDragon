"""已登录云客户端的入场分支。复用 EnterGame 的截图、重试计数和停止处理。"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from one_dragon.base.geometry.rectangle import Rect
from one_dragon.base.screen import screen_utils
from one_dragon.base.screen.screen_area import ScreenArea
from zzz_od.hollow_zero.event.hollow_event_utils import check_in_hollow
from zzz_od.operation.back_to_normal_world import BackToNormalWorld

if TYPE_CHECKING:
    from one_dragon.base.operation.operation_round_result import OperationRoundResult
    from one_dragon.base.screen.screen_loader import ScreenContext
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


class _CloudMatchArea(ScreenArea):
    """识别使用云端参数，画面编辑器保存原始分档定义。"""

    def __init__(self, source: ScreenArea, **parameters):
        self.__dict__.update(vars(source))
        self._source = source
        self.__dict__.update(parameters)

    def to_dict(self) -> dict:
        return self._source.to_dict()


def load_cloud_screens(loader: ScreenContext) -> None:
    loader.load_extra_screen_dir(str(Path(__file__).with_name('screen_info')))

    def match_area(page, name, **parameters):
        area = loader.get_area(page, name)
        if area is not None:
            source = area._source if isinstance(area, _CloudMatchArea) else area
            loader.get_screen(page).upsert_area(_CloudMatchArea(source, **parameters))

    # 云视频压缩和高亮动画会扩大黄色背景的色域。只取被选中标签的文字。
    for tab in ('目标', '日常', '训练', '作战', '战术'):
        match_area(
            f'快捷手册-{tab}',
            f'TAB-{tab}',
            color_range=[[175, 130, 0], [255, 238, 108]],
            lcs_percent=1.0,
        )
    # 未选中的标签是灰字，去掉颜色过滤后由原有文字和区域共同确认。
    match_area('迷失之地-入口-周期', '按钮-常规', color_range=None)
    # 高亮随时间变色。原图读「周期」，用本页独有的「矩阵行动」与常规页区分。
    match_area('迷失之地-入口-周期', '按钮-周期', color_range=None)
    match_area('迷失之地-入口-周期', '区域-矩阵行动', id_mark=True)
    # 入口页底部的「前往挑战」也能模糊命中「开始挑战」，编队页须同时看见顶部标签。
    match_area('迷失之地-矩阵行动-编队选择', '预备编队', id_mark=True)
    match_area('大世界', '小地图', gamepad_key='map_3d')
    # 云端首领血条的头像位置和配色均随敌人改变，左端的双条交界保持固定。
    match_area(
        '恶名狩猎',
        '标识-BOSS血条',
        pc_rect=Rect(1065, 30, 1210, 110),
        template_sub_dir='macos_cloud',
        template_id='boss_gauge',
        template_match_threshold=0.86,
    )
    loader.reload(from_memory=True)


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


def cloud_entry(op: EnterGame) -> OperationRoundResult:
    """点击已识别的会话入口，进入后由大世界标志确认完成。"""
    if op.force_login:
        return op.round_fail('请使用云客户端当前已登录账号')
    if op.operation_usage_time > 300:
        return op.round_fail('云游戏入场超时，请检查排队、网络或登录提示')
    if op.last_screenshot is None:
        if op.ctx.controller.game_win.recover_entry_focus():
            return op.round_retry('切回云客户端，等待窗口画面', wait=1)
        return op.round_retry('云游戏窗口不可见或没有有效画面', wait=1)
    previous = op.ctx.screen_loader.current_screen_name
    current = op.check_and_update_current_screen(screen_name_list=ENTRY_SCREENS)
    if current in WORLD or current in IN_GAME_PANELS:
        op.ctx.controller.check_session = False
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
            op.ctx.controller.check_session = False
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
        result = BackToNormalWorld(op.ctx).check_compendium(op.last_screenshot)
        if result is not None:
            return (
                op.round_wait('关闭快捷手册', wait=1) if result.is_success else result
            )
    return op.round_retry('等待云游戏画面，遇到登录、付费或确认提示请手动处理', wait=2)
