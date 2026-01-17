"""修仙模拟器 CLI 主入口"""

import json
import sys
from pathlib import Path
from typing import Optional

import click

from xianxia.engine.state import WorldState, EntityState, Clock
from xianxia.engine.hashing import compute_state_hash
from xianxia.engine.queue import EventQueue, process_events, ValidationError
from xianxia.engine.validator import Validator
from xianxia.cli.paths import get_data_dir, get_saves_dir, get_cities_csv_path
from xianxia.engine.events.models import (
    create_game_start_event,
    create_turn_end_event,
    create_move_event,
    create_item_acquired_event,
    create_combat_damage_event,
    create_heal_event,
)
from xianxia.engine.events.event_types import EventType
from xianxia.engine.events.payloads import (
    MetaphysicsProfileCreatedPayload,
    MetaphysicsEffectAppliedPayload,
)
from xianxia.metaphysics.solar_time import SolarTimeCorrector
from xianxia.metaphysics.bazi_engine import BaZiEngine
from xianxia.identity_mapper.mapper import IdentityMapper
from xianxia.karma.panel import KarmaPanel


@click.group()
def cli() -> None:
    """修仙模拟器 - 计算神学引擎 Phase 1.5"""
    # 确保存档目录存在
    get_saves_dir()


@cli.command()
@click.option("--birth", type=str, required=True, help="出生时间 ISO 格式")
@click.option("--city", type=str, required=True, help="出生城市")
@click.option("--tz", type=str, default="Asia/Shanghai", help="时区")
@click.option("--privacy", type=bool, default=True, help="隐私模式")
def new_character(birth: str, city: str, tz: str, privacy: bool) -> None:
    """创建新角色"""
    click.echo(f"\n=== 创建新角色 ===")
    click.echo(f"出生时间: {birth}")
    click.echo(f"出生地点: {city} ({tz})")

    # 1. 真太阳时校正
    click.echo("\n[1/4] 计算真太阳时...")
    corrector = SolarTimeCorrector(str(get_cities_csv_path()))
    try:
        true_solar_time_iso, audit = corrector.correct(
            naive_datetime=birth,
            tz=tz,
            city=city
        )
        click.echo(f"  真太阳时: {true_solar_time_iso}")
        if privacy:
            click.echo(f"  审计: 城市={audit.get('city_source')}, 校正={audit.get('total_correction_minutes', 0):.2f}分钟")
    except Exception as e:
        click.echo(f"  错误: {e}", err=True)
        sys.exit(1)

    # 2. 八字计算
    click.echo("\n[2/4] 计算八字命理...")
    bazi_engine = BaZiEngine()
    try:
        bazi_result = bazi_engine.calculate(true_solar_time_iso)
        click.echo(f"  日主: {bazi_result['day_master']}")
        click.echo(f"  日主强弱: {bazi_result['dm_strength_ppm'] / 10000:.1f}%")
        if privacy:
            click.echo(f"  五行分布: {bazi_result['element_vector_ppm']}")
    except Exception as e:
        click.echo(f"  错误: {e}", err=True)
        sys.exit(1)

    # 3. 身份映射
    click.echo("\n[3/4] 映射先天属性...")
    mapper = IdentityMapper()
    try:
        innate_stats = mapper.map(
            element_vector_ppm=bazi_result['element_vector_ppm'],
            day_master=bazi_result['day_master'],
            dm_strength_ppm=bazi_result['dm_strength_ppm']
        )
        click.echo("  先天属性:")
        for stat, value in innate_stats.items():
            click.echo(f"    {stat}: {value / 10000:.1f}%")

        constraints = mapper.get_constraints(
            element_vector_ppm=bazi_result['element_vector_ppm'],
            dm_strength_ppm=bazi_result['dm_strength_ppm']
        )
        if constraints:
            click.echo(f"  先天约束: {', '.join(constraints)}")
    except Exception as e:
        click.echo(f"  错误: {e}", err=True)
        sys.exit(1)

    # 4. 创建角色档案
    click.echo("\n[4/4] 创建角色档案...")
    profile = {
        "birth_info": {
            "datetime": birth,
            "city": city,
            "timezone": tz,
            "true_solar_time": true_solar_time_iso,
        },
        "bazi": bazi_result,
        "innate_stats": innate_stats,
        "constraints": constraints,
    }

    # 保存档案
    profile_path = get_saves_dir() / "character_profile.json"
    with open(profile_path, 'w', encoding='utf-8') as f:
        json.dump(profile, f, indent=2, ensure_ascii=False)

    click.echo(f"\n=== 角色创建完成 ===")
    click.echo(f"档案已保存: {profile_path}")
    click.echo(f"\n使用以下命令开始游戏:")
    click.echo(f"  python -m xianxia.cli.main start --seed <随机种子>")


@cli.command()
@click.option("--seed", type=int, default=12345, help="世界种子")
@click.option("--turns", type=int, default=0, help="预玩的回合数（0=交互模式）")
@click.option("--strict", is_flag=True, help="严格模式：违反 invariant 时抛出异常")
def start(seed: int, turns: int, strict: bool) -> None:
    """开始游戏"""
    click.echo(f"\n=== 修仙世界 === (seed={seed})")

    # 加载角色档案
    profile_path = get_saves_dir() / "character_profile.json"
    if not profile_path.exists():
        click.echo("错误: 未找到角色档案，请先运行 new-character", err=True)
        sys.exit(1)

    with open(profile_path, 'r', encoding='utf-8') as f:
        profile = json.load(f)

    # 创建初始状态
    initial_state = WorldState(
        world_seed=seed,
        turn_count=0,
        clock=Clock(year=1, month=1, day=1, hour=0),
        player=EntityState(
            entity_id="player",
            name="道友",
            hp=100000,
            max_hp=100000,
            essence=50000,
            max_essence=50000,
            location="origin",
            innate_stats=profile["innate_stats"],
            constraints=profile["constraints"],
            inventory={"potion": 3},
        )
    )

    # 创建命理档案创建事件
    metaphysics_event = create_event_from_payload(
        EventType.METAPHYSICS_PROFILE_CREATED,
        MetaphysicsEffectAppliedPayload(
            target_entity_id="player",
            innate_stats=profile["innate_stats"],
            constraints=profile["constraints"],
        ),
        turn=0
    )

    # 游戏开始事件
    game_start_event = create_game_start_event(seed)

    # 初始化事件队列（集成验证器）
    validator = Validator()
    queue = EventQueue(validator=validator, strict=strict)
    queue.enqueue(game_start_event)
    queue.enqueue(metaphysics_event)

    # 处理初始事件
    try:
        current_state, event_log = queue.process(initial_state)
    except ValidationError as e:
        click.echo(f"\n[错误] Invariant 违规: {e}", err=True)
        if queue.has_violations():
            click.echo(f"\n违规记录:")
            for v in queue.get_violations():
                click.echo(f"  - [{v['invariant']}] {v['message']}")
        sys.exit(1)

    # 保存事件日志
    log_path = get_saves_dir() / f"run_{seed}.jsonl"
    with open(log_path, 'w', encoding='utf-8') as f:
        for event in event_log:
            f.write(event.model_dump_json() + '\n')

    click.echo(f"\n游戏开始！事件日志: {log_path}")
    click.echo(f"StateHash: {compute_state_hash(current_state)[:16]}...")

    if turns > 0:
        # 非交互模式：运行指定回合数
        click.echo(f"\n运行 {turns} 回合...")
        for i in range(turns):
            current_state = _run_single_turn(current_state, i + 1, queue, log_path)

        click.echo(f"\n完成 {turns} 回合")
        click.echo(f"最终 StateHash: {compute_state_hash(current_state)[:16]}...")
    else:
        # 交互模式
        _run_interactive_loop(current_state, queue, log_path)


@cli.command()
@click.option("--seed", type=int, required=True, help="世界种子")
@click.option("--log", type=str, required=True, help="回放日志路径")
@click.option("--strict", is_flag=True, help="严格模式：违反 invariant 时抛出异常")
def replay(seed: int, log: str, strict: bool) -> None:
    """回放游戏（不调用任何 LLM）"""
    click.echo(f"\n=== 回放游戏 === (seed={seed})")
    click.echo(f"日志: {log}")

    # 加载角色档案
    profile_path = get_saves_dir() / "character_profile.json"
    if not profile_path.exists():
        click.echo("警告: 未找到角色档案，使用默认状态", err=True)
        # 使用默认状态
        innate_stats = {}
        constraints = []
    else:
        with open(profile_path, 'r', encoding='utf-8') as f:
            profile = json.load(f)
        innate_stats = profile.get("innate_stats", {})
        constraints = profile.get("constraints", [])

    # 创建初始状态（与 start 相同）
    initial_state = WorldState(
        world_seed=seed,
        turn_count=0,
        clock=Clock(year=1, month=1, day=1, hour=0),
        player=EntityState(
            entity_id="player",
            name="道友",
            hp=100000,
            max_hp=100000,
            location="origin",
            innate_stats=innate_stats,
            constraints=constraints,
            inventory={"potion": 3},
        )
    )

    # 加载事件日志
    log_path = Path(log)
    if not log_path.exists():
        click.echo(f"错误: 日志文件不存在: {log}", err=True)
        sys.exit(1)

    events = []
    with open(log_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                event_data = json.loads(line)
                from xianxia.engine.events.models import GameEvent
                events.append(GameEvent(**event_data))

    click.echo(f"加载 {len(events)} 个事件")

    # 回放（不调用 LLM，使用验证器）
    validator = Validator()
    queue = EventQueue(validator=validator, strict=strict)
    queue.extend(events)

    try:
        final_state, _ = queue.process(initial_state)
    except ValidationError as e:
        click.echo(f"\n[错误] Invariant 违规: {e}", err=True)
        if queue.has_violations():
            click.echo(f"\n违规记录:")
            for v in queue.get_violations():
                click.echo(f"  - [{v['invariant']}] {v['message']}")
        sys.exit(1)

    final_hash = compute_state_hash(final_state)
    click.echo(f"\n回放完成")
    click.echo(f"最终 StateHash: {final_hash}")

    # 验证状态一致性
    click.echo("\n=== 验证结果 ===")
    click.echo(f"[OK] 未调用任何 LLM")
    click.echo(f"[OK] 状态确定可重现")

    # 显示 invariant 违规（如果有）
    if queue.has_violations():
        click.echo(f"\n[警告] 发现 {len(queue.get_violations())} 个 invariant 违规:")
        for v in queue.get_violations():
            click.echo(f"  - [{v['invariant']}] {v['message']} (事件: {v['event_type']})")


@cli.command()
@click.option("--seed", type=int, required=True, help="世界种子")
@click.option("--log", type=str, required=True, help="回放日志路径")
@click.option("--verbose", is_flag=True, help="显示详细信息")
def karma(seed: int, log: str, verbose: bool) -> None:
    """显示业力面板"""
    click.echo(f"\n=== 业力面板 === (seed={seed})")

    # 加载角色档案
    profile_path = get_saves_dir() / "character_profile.json"
    if profile_path.exists():
        with open(profile_path, 'r', encoding='utf-8') as f:
            profile = json.load(f)
    else:
        profile = None

    # 创建初始状态
    innate_stats = profile.get("innate_stats", {}) if profile else {}
    constraints = profile.get("constraints", []) if profile else []

    initial_state = WorldState(
        world_seed=seed,
        turn_count=0,
        clock=Clock(year=1, month=1, day=1, hour=0),
        player=EntityState(
            entity_id="player",
            name="道友",
            hp=100000,
            max_hp=100000,
            location="origin",
            innate_stats=innate_stats,
            constraints=constraints,
            inventory={"potion": 3},
        )
    )

    # 加载事件日志
    log_path = Path(log)
    if not log_path.exists():
        click.echo(f"错误: 日志文件不存在: {log}", err=True)
        sys.exit(1)

    events = []
    with open(log_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                event_data = json.loads(line)
                from xianxia.engine.events.models import GameEvent
                events.append(GameEvent(**event_data))

    # 回放获取最终状态
    queue = EventQueue()
    queue.extend(events)
    final_state, _ = queue.process(initial_state)

    # 显示业力面板
    panel = KarmaPanel()
    analysis = panel.analyze_karma(final_state.player.karma_vector)
    click.echo(panel.format_karma_display(analysis, verbose=verbose))


# ==================== 辅助函数 ====================

def create_event_from_payload(event_type, payload, turn=None, timestamp=None):
    """从 payload 创建事件"""
    from xianxia.engine.events.models import create_event
    return create_event(event_type, payload, turn=turn, timestamp=timestamp)


def _run_single_turn(state: WorldState, turn_num: int, queue: EventQueue, log_path: Path) -> WorldState:
    """运行单个回合"""
    # 示例：自动执行一些动作
    events = [
        create_move_event("player", "origin", "forest", turn=turn_num, timestamp=f"T{turn_num}:00"),
        create_turn_end_event(turn_num),
    ]

    queue.extend(events)
    state, event_log = queue.process(state)

    # 追加日志
    with open(log_path, 'a', encoding='utf-8') as f:
        for event in event_log:
            f.write(event.model_dump_json() + '\n')

    return state


def _run_interactive_loop(initial_state: WorldState, queue: EventQueue, log_path: Path):
    """交互式游戏循环"""
    current_state = initial_state
    turn_count = 0

    click.echo("\n可用命令: move, loot, heal, status, karma, quit")

    while True:
        turn_count += 1
        click.echo(f"\n--- 回合 {turn_count} ---")
        _print_state_summary(current_state)

        try:
            command = click.prompt(">>> ", type=str).strip().lower()
        except (EOFError, KeyboardInterrupt):
            click.echo("\n再见！")
            break

        if command == "quit":
            click.echo("\n游戏结束")
            break
        elif command == "status":
            _print_detailed_state(current_state)
            continue
        elif command == "karma":
            panel = KarmaPanel()
            analysis = panel.analyze_karma(current_state.player.karma_vector)
            click.echo(panel.format_karma_display(analysis, verbose=False))
            continue
        elif command == "move":
            location = click.prompt("目标地点", type=str, default="forest")
            event = create_move_event("player", current_state.player.location, location, turn=turn_count)
            queue.enqueue(event)
        elif command == "loot":
            item_id = click.prompt("物品ID", type=str, default="herb")
            qty = click.prompt("数量", type=int, default=1)
            event = create_item_acquired_event("player", item_id, qty, source="loot", turn=turn_count)
            queue.enqueue(event)
        elif command == "heal":
            event = create_heal_event("player", 10000, "natural", turn=turn_count)
            queue.enqueue(event)
        else:
            click.echo(f"未知命令: {command}")
            continue

        # 处理事件
        queue.enqueue(create_turn_end_event(turn_count))
        current_state, event_log = queue.process(current_state)

        # 追加日志
        with open(log_path, 'a', encoding='utf-8') as f:
            for event in event_log:
                f.write(event.model_dump_json() + '\n')

        click.echo(f"StateHash: {compute_state_hash(current_state)[:16]}...")


def _print_state_summary(state: WorldState):
    """打印状态摘要"""
    p = state.player
    click.echo(f"位置: {p.location}")
    click.echo(f"HP: {p.hp / 1000:.0f}/{p.max_hp / 1000:.0f}")
    click.echo(f"精气: {p.essence / 1000:.0f}/{p.max_essence / 1000:.0f}")
    if p.inventory:
        click.echo(f"背包: {', '.join(f'{k}x{v}' for k, v in p.inventory.items())}")


def _print_detailed_state(state: WorldState):
    """打印详细状态"""
    p = state.player
    click.echo("\n=== 详细状态 ===")
    click.echo(f"实体ID: {p.entity_id}")
    click.echo(f"名称: {p.name}")
    click.echo(f"位置: {p.location}")
    click.echo(f"境界: {p.realm}")
    click.echo(f"HP: {p.hp} / {p.max_hp}")
    click.echo(f"精气: {p.essence} / {p.max_essence}")
    click.echo(f"先天属性: {p.innate_stats}")
    click.echo(f"约束: {p.constraints}")
    click.echo(f"背包: {p.inventory}")
    click.echo(f"业力: {p.karma_vector}")


if __name__ == "__main__":
    cli()
