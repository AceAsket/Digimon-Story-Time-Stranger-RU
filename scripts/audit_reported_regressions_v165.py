#!/usr/bin/env python3
"""Fail-closed audit for localization regressions reported by players.

This check is intentionally strict: the fixtures below are confirmed edits, not
heuristic candidates.  A release must stop if a row disappears, becomes
ambiguous, changes unexpectedly, or one of the known broken forms returns.
"""

from __future__ import annotations

import csv
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from fix_confirmed_calque_tail_v168 import UPDATES as CONFIRMED_CALQUE_UPDATES
from fix_character_creation_v170 import UPDATES as CHARACTER_CREATION_UPDATES
from fix_common_message_dx11_proofread_v175 import UPDATES as COMMON_DX11_UPDATES
from fix_common_message_proofread_v174 import UPDATES as COMMON_MESSAGE_UPDATES
from fix_key_help_proofread_v176 import UPDATES as KEY_HELP_UPDATES
from fix_system_messages_proofread_v177 import UPDATES as SYSTEM_MESSAGE_UPDATES
from fix_tutorials_proofread_v178 import UPDATES as TUTORIAL_UPDATES
from fix_effects_and_tamer_skills_proofread_v179 import UPDATES as EFFECTS_TAMER_UPDATES
from fix_skill_names_and_descriptions_proofread_v180 import UPDATES as SKILL_PROOFREAD_UPDATES
from fix_items_proofread_v181 import UPDATES as ITEM_PROOFREAD_UPDATES
from fix_main_story_early_proofread_v182 import UPDATES as MAIN_STORY_EARLY_UPDATES
from fix_main_story_middle_proofread_v183 import UPDATES as MAIN_STORY_MIDDLE_UPDATES
from fix_main_story_late_proofread_v184 import UPDATES as MAIN_STORY_LATE_UPDATES
from fix_main_story_final_proofread_v185 import UPDATES as MAIN_STORY_FINAL_UPDATES
from fix_global_story_terms_v186 import REPLACEMENTS as GLOBAL_STORY_TERM_REPLACEMENTS
from fix_side_npc_proofread_v187 import UPDATES as SIDE_NPC_TRANSFORMS
from fix_chat_digiline_proofread_v188 import UPDATES as CHAT_DIGILINE_TRANSFORMS
from fix_profiles_and_dlc_proofread_v189 import (
    DLC_UPDATES,
    PROFILE_UPDATES,
    PROFILE_RELATIVE,
    wrapped as wrap_profile,
)
from fix_final_crosscheck_v190 import UPDATES as FINAL_CROSSCHECK_TRANSFORMS
from fix_gender_recheck_punctuation_v192 import REPLACEMENTS as GENDER_RECHECK_PUNCTUATION_UPDATES
from fix_issue_2_ui_v171 import UPDATES as ISSUE_2_UI_UPDATES
from fix_reported_scenes_v167 import UPDATES as REPORTED_SCENE_UPDATES
from fix_t01_npc_context_v169 import UPDATES as T01_NPC_CONTEXT_UPDATES


ROOT = Path(__file__).resolve().parents[1]
CSV_ROOT = ROOT / "csv"


@dataclass(frozen=True)
class Fixture:
    package: str
    relative: str
    row_id: str
    column: int
    expected: str


def fixture(
    relative: str,
    row_id: str,
    expected: str,
    *,
    package: str = "patch_text01",
    column: Optional[int] = None,
) -> Fixture:
    if column is None:
        column = 2 if relative.startswith("message/") else 1
    if package == "patch_text01":
        for old, new, _ in GLOBAL_STORY_TERM_REPLACEMENTS:
            expected = expected.replace(old, new)
        for transform_relative, transform_row_id, old, new in SIDE_NPC_TRANSFORMS:
            if relative == transform_relative and row_id == transform_row_id:
                expected = expected.replace(old, new)
        for transform_relative, transform_row_id, old, new in CHAT_DIGILINE_TRANSFORMS:
            if relative == transform_relative and row_id == transform_row_id:
                expected = expected.replace(old, new)
        for transform_relative, transform_row_id, old, new in FINAL_CROSSCHECK_TRANSFORMS:
            if relative == transform_relative and row_id == transform_row_id:
                expected = expected.replace(old, new)
        punctuation_text = GENDER_RECHECK_PUNCTUATION_UPDATES.get(relative, {}).get(row_id)
        if punctuation_text is not None:
            expected = punctuation_text
        if relative == PROFILE_RELATIVE:
            for profile_row_id, _, final_text in PROFILE_UPDATES:
                if row_id == profile_row_id:
                    expected = wrap_profile(final_text)
    for dlc_package, dlc_relative, dlc_row_id, _, old, new in DLC_UPDATES:
        if package == dlc_package and relative == dlc_relative and row_id == dlc_row_id:
            expected = expected.replace(old, new)
    return Fixture(package, relative, row_id, column, expected)


FIXTURES: list[Fixture] = [
    fixture("text/char_name.mbe/000_Sheet1.csv", "char_WANYAMON", "Ванямон"),
    fixture("text/char_name.mbe/000_Sheet1.csv", "char_MECHANORIMON", "Механоримон"),
    fixture("text/char_name.mbe/000_Sheet1.csv", "char_VAMDEMON", "Вамдемон"),
    fixture("text/char_name.mbe/000_Sheet1.csv", "char_CENTRAL_TOWN", "Центральный город"),
    fixture("text/item_name.mbe/000_Sheet1.csv", "1142", "Известный баг"),
    fixture("text/item_ruby.mbe/000_Sheet1.csv", "1142", "Известный баг"),
    fixture(
        "text/skill_name_dlc03.mbe/000_Sheet1.csv",
        "24497",
        "Известный баг",
        package="addcont_03_text01",
    ),
    fixture(
        "text/jogress_skill_name_dlc03.mbe/000_Sheet1.csv",
        "24497",
        "Известный баг",
        package="addcont_03_text01",
    ),
    fixture("text/skill_name.mbe/000_Sheet1.csv", "31011", "Исцеление"),
    fixture("text/skill_ruby.mbe/000_Sheet1.csv", "31011", "Исцеление"),
    fixture("text/jogress_skill_name.mbe/000_Sheet1.csv", "31011", "Исцеление"),
    fixture("text/info_message.mbe/000_Sheet1.csv", "10110100", "Получено: {fc9Капсула ОЗ I x5}."),
    fixture(
        "text/personality_skill_explanation.mbe/000_Sheet1.csv",
        "21",
        "Снижает расход ОС на восстанавливающие навыки на 10%.",
    ),
    fixture(
        "text/item_explanation.mbe/000_Sheet1.csv",
        "83",
        "Драгоценный камень, добываемый из моллюсков.\n"
        "Не путать с чёрным жемчугом, который создаёт Сякомон.\n"
        "Можно продать по высокой цене.",
    ),
    fixture(
        "text/item_explanation.mbe/000_Sheet1.csv",
        "20001",
        "Предмет для Дигифермы.\n"
        "Разместите его по своему вкусу.",
    ),
    fixture(
        "message/d10.mbe/000_Sheet1.csv",
        "f_d1001_0030_0010",
        "*вздох* Бесполезно... Эту дверь заклинило.",
    ),
    fixture(
        "message/d10.mbe/000_Sheet1.csv",
        "f_d1001_0030_0020",
        "Но если мы не пройдём через эту дверь, начнётся\n"
        "серьёзный конфликт. Неужели её никак не открыть?",
    ),
    fixture(
        "message/d14.mbe/000_Sheet1.csv",
        "f_d1405_0050_0010",
        "Пиёмон без сознания... Перед этим он что-то говорил\n"
        "о войне между дигимонами...",
    ),
    fixture(
        "message/d14.mbe/000_Sheet1.csv",
        "f_d1405_0060_0010",
        "Пиёмон без сознания... Неужели между дигимонами\n"
        "действительно идёт война?",
    ),
    fixture(
        "message/m030.mbe/000_Sheet1.csv",
        "m030_010_090",
        "Какое-то «здание павительства»... взорвалось?\nТы вообще о чём?",
    ),
    fixture(
        "message/rumor_npc.mbe/000_Sheet1.csv",
        "r_d1403_0010_0010",
        "Что здесь вообще происходит?!",
    ),
    fixture(
        "message/m020.mbe/000_Sheet1.csv",
        "m020_130_022",
        "Произошло загадочное нападение.",
    ),
    fixture(
        "text/digitter_message.mbe/000_Sheet1.csv",
        "field_14_020_1",
        "Обнаружена неизвестная фазово-электронная форма жизни.\n"
        "Возможно, она что-то знает. Попробуй установить контакт.",
    ),
    fixture(
        "text/digitter_message.mbe/000_Sheet1.csv",
        "main_020_160_010",
        "Контакт с неизвестной фазово-электронной формой\n"
        "жизни даст ценный материал для анализа.",
    ),
    fixture(
        "text/digitter_message.mbe/000_Sheet1.csv",
        "main_020_160_011",
        "Данные изучит аналитический отдел.\nПродолжай расследование.",
    ),
    fixture("message/digimon_chat.mbe/000_Sheet1.csv", "pata_001_1_replay", "Да, всё верно."),
    fixture("message/digimon_chat.mbe/000_Sheet1.csv", "pata_001_2_replay", "Ты что-то натворил?"),
    fixture("message/digimon_chat.mbe/000_Sheet1.csv", "pata_001_3_replay", "Тебя кто-то обидел?"),
    fixture(
        "message/digimon_chat.mbe/000_Sheet1.csv",
        "pata_001_4_replay",
        "Давай я извинюсь за того, кто виноват.",
    ),
    fixture(
        "message/s050_038.mbe/000_Sheet1.csv",
        "s050_038_0030",
        "Да ладно! О тебе говорит весь город — тебя тут знает каждый!",
    ),
    fixture(
        "message/s050_038.mbe/000_Sheet1.csv",
        "s050_038_0150",
        "Материалы лежат прямо у входа в Центральную башню.\n"
        "Я на тебя рассчитываю!",
    ),
    fixture(
        "message/s050_038.mbe/000_Sheet1.csv",
        "s050_038_0210",
        "Скорее, давай их сюда! ...Идеально. Спасибо.",
    ),
    fixture(
        "message/s050_041.mbe/000_Sheet1.csv",
        "s050_041_0060",
        "Вдруг с ним что-то случилось... Хотя он тот ещё лентяй\n"
        "и часто спит на посту.",
    ),
    fixture(
        "message/s050_041.mbe/000_Sheet1.csv",
        "s050_041_0070",
        "Но если с ним и правда что-то случилось, это уже серьёзно...\n"
        "Лучше всё-таки проверить.",
    ),
    fixture(
        "message/s050_041.mbe/000_Sheet1.csv",
        "s050_041_0180",
        "Как это вышло?.. Ах да. Я смотрел под ноги, пока убирал\n"
        "мусор, и в кого-то врезался...",
    ),
    fixture(
        "message/rumor_npc.mbe/000_Sheet1.csv",
        "r_d0501_0010_0050",
        "Нашу артиллерийскую батарею захватили...",
    ),
    fixture(
        "message/d05.mbe/000_Sheet1.csv",
        "f_d0501_0080_0010",
        "Так это вы прибыли на Блимпмоне?\nКуда ни глянь — всюду вы!",
    ),
    fixture(
        "message/d05.mbe/000_Sheet1.csv",
        "f_d0501_0080_0030",
        "На нас напали Титаны. Тут теперь не до сна.\nБерегите себя!",
    ),
    fixture(
        "message/s200_148.mbe/000_Sheet1.csv",
        "s200_148_140",
        "Хм... Точно! Можешь раздобыть одежду в стиле дигимонов\n"
        "и примерить её?",
    ),
    fixture(
        "message/s200_148.mbe/000_Sheet1.csv",
        "s200_148_200",
        "Теперь ты выглядишь как дигимон — это должно\n"
        "их немного успокоить!",
    ),
    fixture(
        "message/s200_148.mbe/000_Sheet1.csv",
        "s200_148_431",
        "{next}Всё благодаря костюмам.",
    ),
    fixture(
        "message/d05.mbe/000_Sheet1.csv",
        "f_d0502_0140_0020",
        "Отлично, спасибо! Теперь мы сможем выбраться.",
    ),
    fixture(
        "message/d05.mbe/000_Sheet1.csv",
        "f_d0502_0140_0030",
        "Это немного, но держи. Надеюсь, пригодится!",
    ),
    fixture(
        "message/d05.mbe/000_Sheet1.csv",
        "f_d0551_0010_0080",
        "Потрясающе, Наномон! Ещё одна первоклассная идея!\n"
        "Прими моё уважение!",
    ),
]


QUEST_LAYOUT_FIXTURES = {
    "920": (
        "Здесь полно скользких дигимонов! Постарайтесь\n"
        "не испачкаться в их слизи и какашках.\n"
        "Продержитесь до конца — и победа ваша!"
    ),
    "921": (
        "Какие они крутые и свирепые! Я собрал здесь\n"
        "всех своих любимых дигимонов.\n"
        "Продержитесь до конца — и победа ваша!"
    ),
    "922": (
        "Океан полон тайн! Его экосистема совсем\n"
        "не похожа на сухопутную.\n"
        "Продержитесь до конца — и победа ваша!"
    ),
    "923": (
        "Берегитесь палящего пламени: оно сжигает\n"
        "всё на своём пути! Одно касание —\n"
        "и вы обратитесь в пепел. Уклоняйтесь\n"
        "до конца — и победа ваша!"
    ),
    "930": (
        "Сможете угнаться за улучшенной Лаламон?\n"
        "Доберитесь до цели раньше неё —\n"
        "и победа ваша!"
    ),
    "931": (
        "Сможете угнаться за улучшенной Витчмон?\n"
        "Доберитесь до цели раньше неё —\n"
        "и победа ваша!"
    ),
    "932": (
        "Сможете угнаться за улучшенным Вингдрамоном?\n"
        "Доберитесь до цели раньше него —\n"
        "и победа ваша!"
    ),
    "933": (
        "Сможете угнаться за улучшенным\n"
        "Магна Гарурумоном? Доберитесь до цели\n"
        "раньше него — и победа ваша!"
    ),
    "945": (
        "Тема — самураи и ниндзя! Доберитесь\n"
        "до дальнего конца и победите босса\n"
        "за отведённое время. Подсказка:\n"
        "босс — мастер камайтачи!"
    ),
    "946": (
        "Тема — арктический рай! Доберитесь\n"
        "до дальнего конца и победите босса\n"
        "за отведённое время. Подсказка:\n"
        "у него острые рога из мифрила."
    ),
    "947": (
        "Тема — мир динозавров! Доберитесь\n"
        "до дальнего конца и победите босса\n"
        "за отведённое время. Подсказка: его челюсти\n"
        "прогрызают даже самую прочную броню."
    ),
    "948": (
        "Тема — царство насекомых! Доберитесь\n"
        "до дальнего конца и победите босса\n"
        "за отведённое время. Подсказка:\n"
        "босс — монарх насекомых из тёмного леса."
    ),
    "950": (
        "Защитите гигантское ДигиМясо от дигимонов!\n"
        "Летающих дигимонов легко не заметить,\n"
        "так что будьте осторожны. Победите всех\n"
        "врагов — и победа ваша!"
    ),
    "951": (
        "Защитите гигантское ДигиМясо от дигимонов!\n"
        "Берегитесь вспыльчивых дигимонов:\n"
        "они будут нападать на вас. Победите всех\n"
        "врагов — и победа ваша!"
    ),
    "952": (
        "Защитите гигантское ДигиМясо от дигимонов!\n"
        "Берегитесь СкаллМаммона: он медлителен,\n"
        "но очень вынослив. Победите всех врагов —\n"
        "и победа ваша!"
    ),
    "953": (
        "Защитите гигантское ДигиМясо от дигимонов!\n"
        "Берегитесь резких рывков летающих\n"
        "дигимонов. Победите всех врагов —\n"
        "и победа ваша!"
    ),
    "970": (
        "Открыто Внешнее подземелье!\n"
        "Сражайтесь с противниками себе по силам,\n"
        "получайте опыт и развивайте дигимонов.\n"
        "Вход свободный — сражайтесь сколько захотите!"
    ),
    "971": (
        "Открыто Внешнее подземелье!\n"
        "Сражайтесь с противниками себе по силам,\n"
        "зарабатывайте иены и развивайте дигимонов.\n"
        "Вход свободный — сражайтесь сколько захотите!"
    ),
    "972": (
        "Открыто Внешнее подземелье!\n"
        "Сражайтесь с противниками себе по силам,\n"
        "собирайте материалы и развивайте дигимонов.\n"
        "Вход свободный — сражайтесь сколько захотите!"
    ),
    "980": (
        "Сможете победить участников № 43–56\n"
        "из моей Ультимативной коллекции?\n"
        "Не недооценивайте их! Выберите любой путь\n"
        "и одолейте любых троих, чтобы победить!"
    ),
    "981": (
        "Сможете победить участников № 29–42\n"
        "из моей Ультимативной коллекции?\n"
        "У каждого не один козырь. Выберите любой путь\n"
        "и одолейте любых троих, чтобы победить!"
    ),
    "982": (
        "Сможете победить участников № 15–28\n"
        "из моей Ультимативной коллекции?\n"
        "Их сила огромна! Выберите любой путь\n"
        "и одолейте любых троих, чтобы победить!"
    ),
    "983": (
        "Сможете победить участников № 1–14\n"
        "из моей Ультимативной коллекции?\n"
        "Вам с ними не совладать! Выберите любой путь\n"
        "и одолейте любых троих, чтобы победить!"
    ),
}

for row_id, expected in QUEST_LAYOUT_FIXTURES.items():
    FIXTURES.append(
        fixture("text/quest_outline.mbe/000_Sheet1.csv", row_id, expected)
    )


FARM_DECOR_TEXT = (
    "Предмет для Дигифермы.\n"
    "Разместите его по своему вкусу."
)
MAIN_FARM_DECOR_IDS = [
    *map(str, range(20001, 20016)),
    *map(str, range(20100, 20117)),
    "20300",
    "20301",
    "20500",
    *map(str, range(20502, 20529)),
    *map(str, range(20532, 20550)),
    *map(str, range(20605, 20623)),
    *map(str, range(22001, 22006)),
]

for row_id in MAIN_FARM_DECOR_IDS:
    if row_id != "20001":
        FIXTURES.append(
            fixture(
                "text/item_explanation.mbe/000_Sheet1.csv",
                row_id,
                FARM_DECOR_TEXT,
            )
        )

FIXTURES.extend(
    [
        fixture(
            "text/item_explanation_dlc05.mbe/000_Sheet1.csv",
            "23002",
            FARM_DECOR_TEXT,
            package="addcont_05_text01",
        ),
        fixture(
            "text/item_explanation_dlc07.mbe/000_Sheet1.csv",
            "23001",
            FARM_DECOR_TEXT,
            package="addcont_07_text01",
        ),
    ]
)


for relative in (
    "text/skill_name.mbe/000_Sheet1.csv",
    "text/skill_ruby.mbe/000_Sheet1.csv",
    "text/jogress_skill_name.mbe/000_Sheet1.csv",
):
    FIXTURES.extend(
        [
            fixture(relative, "30151", "Громопад I"),
            fixture(relative, "30152", "Громопад II"),
            fixture(relative, "30153", "Громопад III"),
            fixture(relative, "30301", "Адский сокрушитель I"),
            fixture(relative, "30302", "Адский сокрушитель II"),
            fixture(relative, "30303", "Адский сокрушитель III"),
        ]
    )


for package, relative, row_id, column, _, replacement in REPORTED_SCENE_UPDATES:
    FIXTURES.append(
        fixture(
            relative,
            row_id,
            replacement,
            package=package,
            column=column,
        )
    )


for package, relative, row_id, column, replacement in CONFIRMED_CALQUE_UPDATES:
    FIXTURES.append(
        fixture(
            relative,
            row_id,
            replacement,
            package=package,
            column=column,
        )
    )


for package, relative, row_id, column, replacement in T01_NPC_CONTEXT_UPDATES:
    FIXTURES.append(
        fixture(
            relative,
            row_id,
            replacement,
            package=package,
            column=column,
        )
    )


for package, relative, row_id, column, replacement in CHARACTER_CREATION_UPDATES:
    FIXTURES.append(
        fixture(
            relative,
            row_id,
            replacement,
            package=package,
            column=column,
        )
    )


for package, relative, row_id, column, replacement in ISSUE_2_UI_UPDATES:
    FIXTURES.append(
        fixture(
            relative,
            row_id,
            replacement,
            package=package,
            column=column,
        )
    )


for package, relative, row_id, column, replacement in COMMON_MESSAGE_UPDATES:
    FIXTURES.append(
        fixture(
            relative,
            row_id,
            replacement,
            package=package,
            column=column,
        )
    )


for package, relative, row_id, column, replacement in COMMON_DX11_UPDATES:
    FIXTURES.append(
        fixture(
            relative,
            row_id,
            replacement,
            package=package,
            column=column,
        )
    )


for package, relative, row_id, column, replacement in KEY_HELP_UPDATES:
    FIXTURES.append(
        fixture(
            relative,
            row_id,
            replacement,
            package=package,
            column=column,
        )
    )


for package, relative, row_id, column, replacement in SYSTEM_MESSAGE_UPDATES:
    FIXTURES.append(
        fixture(
            relative,
            row_id,
            replacement,
            package=package,
            column=column,
        )
    )


for package, relative, row_id, column, replacement in TUTORIAL_UPDATES:
    FIXTURES.append(
        fixture(
            relative,
            row_id,
            replacement,
            package=package,
            column=column,
        )
    )


for package, relative, row_id, column, replacement in EFFECTS_TAMER_UPDATES:
    FIXTURES.append(
        fixture(
            relative,
            row_id,
            replacement,
            package=package,
            column=column,
        )
    )


for package, relative, row_id, column, replacement in SKILL_PROOFREAD_UPDATES:
    FIXTURES.append(
        fixture(
            relative,
            row_id,
            replacement,
            package=package,
            column=column,
        )
    )


for package, relative, row_id, column, replacement in ITEM_PROOFREAD_UPDATES:
    FIXTURES.append(
        fixture(
            relative,
            row_id,
            replacement,
            package=package,
            column=column,
        )
    )


for package, relative, row_id, column, replacement in MAIN_STORY_EARLY_UPDATES:
    FIXTURES.append(
        fixture(
            relative,
            row_id,
            replacement,
            package=package,
            column=column,
        )
    )


for package, relative, row_id, column, replacement in MAIN_STORY_MIDDLE_UPDATES:
    FIXTURES.append(
        fixture(
            relative,
            row_id,
            replacement,
            package=package,
            column=column,
        )
    )

for package, relative, row_id, column, replacement in MAIN_STORY_LATE_UPDATES:
    FIXTURES.append(
        fixture(
            relative,
            row_id,
            replacement,
            package=package,
            column=column,
        )
    )

for package, relative, row_id, column, replacement in MAIN_STORY_FINAL_UPDATES:
    FIXTURES.append(
        fixture(
            relative,
            row_id,
            replacement,
            package=package,
            column=column,
        )
    )


# Generated M/F rows are governed by the reviewed gender dataset and audited
# exhaustively by audit_dynamic_gender_inversion_v191.py.  Do not freeze their
# older wording here: neutralized variants are intentionally removed by the
# generator, and retained variants follow the current protagonist-oriented CSV.
FIXTURES[:] = [
    item for item in FIXTURES if not item.row_id.endswith(("__H", "__F"))
]


DISPLAY_FORBIDDEN: list[tuple[str, re.Pattern[str]]] = [
    ("old_bacchusmon", re.compile(r"Бахусмон")),
    ("old_sirenmon", re.compile(r"Сайренмон")),
    ("old_current", re.compile(r"(?<![А-Яа-яЁё])Поток(?:а|у|ом|е)?(?![А-Яа-яЁё])")),
    ("old_gear_forest_case", re.compile(r"Зубчатый Лес")),
    ("old_cosmic_zone_case", re.compile(r"Космическ(?:ая|ую|ой) Зон(?:а|у|ы)")),
    (
        "latin_HP_SP",
        re.compile(r"(?<![A-Za-zА-Яа-яЁё])(?:HP|SP)(?![A-Za-zА-Яа-яЁё])"),
    ),
    ("old_mechanorimon", re.compile(r"Меканоримон")),
    ("old_datamon", re.compile(r"Дейтамон")),
    ("broken_vamdemon_case", re.compile(r"ВаМдемон")),
    ("broken_shogungekomon_name", re.compile(r"С(?:е|ё)гун(?:г|э)[ГгЕеЭэ]?комон", re.I)),
    ("old_central_town", re.compile(r"(?:Сентрал|Централ)[- ]Таун")),
    ("old_central_tower", re.compile(r"(?:Сентрал|Централ)[- ]Тауэр")),
    ("old_unconscious_line", re.compile(r"Ответа нет\.\.\.\s*Пиёмон")),
    ("old_door_pronoun", re.compile(r"пробь[её]мся через него|Неужели его никак нельзя открыть", re.I)),
    ("old_now_calque", re.compile(r"Что вообще происходит прямо сейчас", re.I)),
    ("old_attack_calque", re.compile(r"Здесь произошло странное нападение", re.I)),
    ("old_sample_calque", re.compile(r"Должен быть ценным образцом", re.I)),
    (
        "old_zudomon_site_calque",
        re.compile(r"Я отправлю информацию о необходимых мне материалах на ваш сайт", re.I),
    ),
    ("old_zudomon_fame_gender", re.compile(r"насколько ты знаменит", re.I)),
    ("old_zudomon_handover", re.compile(r"Быстро, отдавай их!\.\.\.\s*Идеальный", re.I)),
    ("broken_skill_numeral", re.compile(r"(?:Гремит Гром|Сокрушитель Ада)\s*,?\s*Я")),
    ("glued_digimon_sentence", re.compile(r"дигимонов\.Вы")),
    (
        "old_digifarm_layout_text",
        re.compile(r"Используйте его, чтобы оформить Дигиферму по своему вкусу\."),
    ),
    ("old_indulge_request_calque", re.compile(r"побаловать меня таким образом", re.I)),
    ("old_indulge_reply_calque", re.compile(r"побаловать себя, я думаю", re.I)),
    ("old_digimon_agreement", re.compile(r"были вызваны Дигимон", re.I)),
    ("old_metal_objective", re.compile(r"Получают большое количество металла", re.I)),
    ("old_digital_version_calque", re.compile(r"перешли на цифровую версию", re.I)),
    ("old_blimpmon_gender", re.compile(r"я что-то сломала", re.I)),
    ("old_blimpmon_travel_verb", re.compile(r"могу поехать куда угодно", re.I)),
    ("old_material_production_calque", re.compile(r"сделать много материала", re.I)),
    ("old_digimental_term", re.compile(r"цифров(?:ое|ые) яйц", re.I)),
    ("old_what_gives_calque", re.compile(r"\bчто да[её]т\?", re.I)),
    ("old_workshop_calque", re.compile(r"пожелания по поводу семинара", re.I)),
    ("old_digitter_killer_story", re.compile(r"близ\w* к убийственной истории", re.I)),
    (
        "old_ambiguous_tremor",
        re.compile(
            r"(?:сильн\w*|ожида\w*|готов\w*)\s+(?:к\s+)?толч(?:ок|к[а-яё]*)",
            re.I,
        ),
    ),
    ("old_office_cancellation_calque", re.compile(r"работа отменена в такой странной ситуации", re.I)),
    ("old_police_turnaround_calque", re.compile(r"поворачивайте обратно", re.I)),
    ("old_trains_pronoun_calque", re.compile(r"они всё ещё не двигаются", re.I)),
    ("old_tremor_warning_calque", re.compile(r"остерегаться сильного толчка", re.I)),
    ("old_character_figure_calque", re.compile(r"подходящ\w*\s+фигур\w*", re.I)),
]


DIALOGUE_FORBIDDEN: list[tuple[str, re.Pattern[str]]] = [
    ("clarify_calque", re.compile(r"\bвнес(?:и|ите) ясность\b", re.I)),
    ("nap_on_clock_calque", re.compile(r"\bдремать по часам\b", re.I)),
    ("whole_situation_calque", re.compile(r"\bцелая ситуация\b", re.I)),
    ("extremely_cruel_calque", re.compile(r"\bкак чрезвычайно жесток\w*\b", re.I)),
    ("heartless_calque", re.compile(r"\bпросто бессердечн\w*\b", re.I)),
    ("be_able_calque", re.compile(r"\bдолжн\w* быть в состоянии\b", re.I)),
    ("little_but_here_calque", re.compile(r"\bэто немного,? но здесь\b", re.I)),
    ("leave_rest_to_me_calque", re.compile(r"\bдальше я сам\b", re.I)),
    ("everywhere_calque", re.compile(r"\bвы повсюду\b", re.I)),
    ("get_help_calque", re.compile(r"\bполучить помощь\b", re.I)),
    ("fellow_digimon_calque", re.compile(r"\bпарень\s*-?\s*дигимон\b", re.I)),
    ("costumes_calque", re.compile(r"\bвс[её] сделали костюмы\b", re.I)),
    ("lowered_eyes_calque", re.compile(r"\bопустил[аи]? глаза\b", re.I)),
    ("break_started_backwards", re.compile(r"вот и начинается мой перерыв", re.I)),
    ("new_order_calque", re.compile(r"новый порядок, на который", re.I)),
    ("just_maybe_calque", re.compile(r"всего лишь возможно", re.I)),
    ("so_much_for_calque", re.compile(r"вот и вс[её] для чемпиона", re.I)),
    ("say_that_again_calque", re.compile(r"можешь сказать (?:это )?(?:ещ[её] раз|снова)", re.I)),
    ("you_dont_say_calque", re.compile(r"^\s*ты не говоришь\?", re.I)),
    ("do_or_die_calque", re.compile(r"сделай или умри", re.I)),
    ("leave_it_to_calque", re.compile(r"предостав(?:ь|ьте) (?:это|их|вс[её]|битву|борьбу|остальное) (?:мне|нам)", re.I)),
    ("leave_her_to_guide_calque", re.compile(r"предоставим ей вести", re.I)),
    ("leave_catching_calque", re.compile(r"предоставь ловлю мне", re.I)),
    ("hold_on_calque", re.compile(r"^\s*держись,? (?:ты|вы)!", re.I)),
    ("be_my_guest_calque", re.compile(r"во что бы то ни стало,? буд(?:ь|ьте) моим гостем", re.I)),
    ("what_for_calque", re.compile(r"покажи им,? зачем это нужно", re.I)),
    ("you_bet_calque", re.compile(r"поэтому я купил это", re.I)),
    ("butterfingers_calque", re.compile(r"осторожно,? пальчики оближешь", re.I)),
    ("guess_what_calque", re.compile(r"^\s*угадай(?:те)? что\?", re.I)),
    ("make_no_mistake_calque", re.compile(r"^\s*не совершай(?:те)? ошибок", re.I)),
    ("far_from_scientific_calque", re.compile(r"далеко от научности", re.I)),
    ("broken_possible_clause", re.compile(r"\bвозможно чтобы\b", re.I)),
    ("broken_common_ground", re.compile(r"\bвообще можно найти\b", re.I)),
    ("standing_out_calque", re.compile(r"\bстояние здесь\b", re.I)),
    ("real_thing_calque", re.compile(r"\bнастоящ(?:ая|ей) вещ", re.I)),
    ("unscientific_thing_calque", re.compile(r"самая ненаучная вещь", re.I)),
    ("full_extent_calque", re.compile(r"в полной мере тех возможностей", re.I)),
    ("all_things_connected_calque", re.compile(r"все вещи связаны", re.I)),
    ("all_things_lost_calque", re.compile(r"все вещи, которые она потеряла", re.I)),
    ("justice_constitutes_calque", re.compile(r"представляет собой справедливость", re.I)),
    ("much_use_calque", re.compile(r"извлечь много пользы", re.I)),
    ("show_your_stuff_calque", re.compile(r"покажи нам свои штучки", re.I)),
    ("think_twice_calque", re.compile(r"дважды подумал бы,? прежде чем делиться", re.I)),
    ("catch_on_existence_calque", re.compile(r"вышла на само существование", re.I)),
    ("same_business_calque", re.compile(r"занимаемся одним и тем же бизнесом", re.I)),
    ("middle_of_mission_calque", re.compile(r"\bв середине миссии\b", re.I)),
    ("war_on_hands_calque", re.compile(r"война на (?:наших|ваших) руках|на руках будет .*война", re.I)),
    ("see_it_done_calque", re.compile(r"сделаю так,? чтобы это было сделано", re.I)),
    ("hard_no_calque", re.compile(r"тв[её]рд(?:ый|ое) [«\"]нет[»\"]", re.I)),
    ("worth_my_time_calque", re.compile(r"если это стоит моего времени", re.I)),
    ("shaking_calque", re.compile(r"что это была за дрожь", re.I)),
    ("important_thing_template", re.compile(r"самая важная вещь из всех", re.I)),
    ("many_things_unknown_template", re.compile(r"много-много вещей, которых я не знаю", re.I)),
]


def normalized(value: str) -> str:
    return value.replace("\r\n", "\n").replace("\r", "\n")


def looks_like_mojibake(value: str) -> bool:
    """Detect a UTF-8 string that becomes better Cyrillic after reverse decoding."""

    original_cyrillic = sum("\u0400" <= char <= "\u04ff" for char in value)
    for encoding in ("cp1251", "latin-1"):
        try:
            repaired = value.encode(encoding).decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
        repaired_cyrillic = sum("\u0400" <= char <= "\u04ff" for char in repaired)
        if repaired != value and repaired_cyrillic > original_cyrillic:
            return True
    return False


def read_rows(path: Path) -> list[list[str]]:
    try:
        raw = path.read_bytes()
    except OSError as error:
        raise RuntimeError(f"cannot read {path}: {error}") from error
    try:
        raw.decode("utf-8-sig", errors="strict")
    except UnicodeDecodeError as error:
        raise RuntimeError(f"invalid UTF-8 in {path}: {error}") from error
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.reader(handle, strict=True))
    except (OSError, csv.Error) as error:
        raise RuntimeError(f"invalid CSV {path}: {error}") from error
    if not rows:
        raise RuntimeError(f"empty CSV: {path}")
    return rows


def display_value(relative: str, row: list[str]) -> Optional[tuple[int, str]]:
    if relative.startswith("message/") and len(row) > 2:
        return 2, row[2]
    if relative.startswith("text/") and len(row) > 1:
        return 1, row[1]
    return None


def context(value: str) -> str:
    return normalized(value).replace("\n", " / ")[:220]


def main() -> int:
    if not CSV_ROOT.is_dir():
        print(f"Regression audit infrastructure error: CSV root not found: {CSV_ROOT}", file=sys.stderr)
        return 2

    documents: dict[tuple[str, str], list[list[str]]] = {}
    issues: list[str] = []

    try:
        for item in FIXTURES:
            marker = (item.package, item.relative)
            if marker not in documents:
                path = CSV_ROOT / item.package / item.relative
                if not path.is_file():
                    raise RuntimeError(f"fixture file not found: {path}")
                documents[marker] = read_rows(path)
            matches = [row for row in documents[marker] if row and row[0] == item.row_id]
            label = f"{item.package}/{item.relative}:{item.row_id}"
            if len(matches) != 1:
                issues.append(f"fixture_row_count {label}: expected 1, found {len(matches)}")
                continue
            row = matches[0]
            if len(row) <= item.column:
                issues.append(f"fixture_missing_column {label}: column {item.column}")
                continue
            actual = normalized(row[item.column])
            expected = normalized(item.expected)
            if actual != expected:
                issues.append(
                    f"fixture_text_mismatch {label}: actual={context(actual)!r}; "
                    f"expected={context(expected)!r}"
                )

        for relative, row_id, _, expected_fragment in SIDE_NPC_TRANSFORMS:
            marker = ("patch_text01", relative)
            if marker not in documents:
                path = CSV_ROOT / marker[0] / marker[1]
                if not path.is_file():
                    raise RuntimeError(f"fragment fixture file not found: {path}")
                documents[marker] = read_rows(path)
            matches = [row for row in documents[marker] if row and row[0] == row_id]
            label = f"patch_text01/{relative}:{row_id}"
            if len(matches) != 1:
                issues.append(f"fragment_fixture_row_count {label}: expected 1, found {len(matches)}")
                continue
            row = matches[0]
            if len(row) <= 2:
                issues.append(f"fragment_fixture_missing_column {label}: column 2")
                continue
            actual = normalized(row[2])
            expected = normalized(expected_fragment)
            if expected not in actual:
                issues.append(
                    f"fragment_fixture_mismatch {label}: actual={context(actual)!r}; "
                    f"expected_fragment={context(expected)!r}"
                )

        for relative, row_id, _, expected_fragment in CHAT_DIGILINE_TRANSFORMS:
            marker = ("patch_text01", relative)
            if marker not in documents:
                path = CSV_ROOT / marker[0] / marker[1]
                if not path.is_file():
                    raise RuntimeError(f"fragment fixture file not found: {path}")
                documents[marker] = read_rows(path)
            matches = [row for row in documents[marker] if row and row[0] == row_id]
            label = f"patch_text01/{relative}:{row_id}"
            if len(matches) != 1:
                issues.append(f"fragment_fixture_row_count {label}: expected 1, found {len(matches)}")
                continue
            column = 2 if relative.startswith("message/") else 1
            row = matches[0]
            if len(row) <= column:
                issues.append(f"fragment_fixture_missing_column {label}: column {column}")
                continue
            actual = normalized(row[column])
            expected = normalized(expected_fragment)
            if expected not in actual:
                issues.append(
                    f"fragment_fixture_mismatch {label}: actual={context(actual)!r}; "
                    f"expected_fragment={context(expected)!r}"
                )

        for row_id, _, final_text in PROFILE_UPDATES:
            marker = ("patch_text01", PROFILE_RELATIVE)
            if marker not in documents:
                path = CSV_ROOT / marker[0] / marker[1]
                if not path.is_file():
                    raise RuntimeError(f"profile fixture file not found: {path}")
                documents[marker] = read_rows(path)
            matches = [row for row in documents[marker] if row and row[0] == row_id]
            label = f"patch_text01/{PROFILE_RELATIVE}:{row_id}"
            if len(matches) != 1:
                issues.append(f"profile_fixture_row_count {label}: expected 1, found {len(matches)}")
                continue
            actual = normalized(matches[0][1])
            expected = normalized(wrap_profile(final_text))
            if actual != expected:
                issues.append(
                    f"profile_fixture_mismatch {label}: actual={context(actual)!r}; "
                    f"expected={context(expected)!r}"
                )

        for package, relative, row_id, column, _, expected_fragment in DLC_UPDATES:
            marker = (package, relative)
            if marker not in documents:
                path = CSV_ROOT / package / relative
                if not path.is_file():
                    raise RuntimeError(f"DLC fixture file not found: {path}")
                documents[marker] = read_rows(path)
            matches = [row for row in documents[marker] if row and row[0] == row_id]
            label = f"{package}/{relative}:{row_id}"
            if len(matches) != 1:
                issues.append(f"DLC_fixture_row_count {label}: expected 1, found {len(matches)}")
                continue
            actual = normalized(matches[0][column])
            expected = normalized(expected_fragment)
            if expected not in actual:
                issues.append(
                    f"DLC_fixture_mismatch {label}: actual={context(actual)!r}; "
                    f"expected_fragment={context(expected)!r}"
                )

        for relative, row_id, _, expected_fragment in FINAL_CROSSCHECK_TRANSFORMS:
            marker = ("patch_text01", relative)
            if marker not in documents:
                path = CSV_ROOT / marker[0] / marker[1]
                if not path.is_file():
                    raise RuntimeError(f"final fixture file not found: {path}")
                documents[marker] = read_rows(path)
            matches = [row for row in documents[marker] if row and row[0] == row_id]
            label = f"patch_text01/{relative}:{row_id}"
            if len(matches) != 1:
                issues.append(f"final_fixture_row_count {label}: expected 1, found {len(matches)}")
                continue
            actual = normalized(matches[0][2])
            expected = normalized(expected_fragment)
            if expected not in actual:
                issues.append(
                    f"final_fixture_mismatch {label}: actual={context(actual)!r}; "
                    f"expected_fragment={context(expected)!r}"
                )

        wanyamon = next(
            item for item in FIXTURES if item.row_id == "char_WANYAMON"
        )
        rows = documents[(wanyamon.package, wanyamon.relative)]
        value = next(row[wanyamon.column] for row in rows if row and row[0] == wanyamon.row_id)
        if value != value.strip():
            issues.append(f"wanyamon_whitespace: {value!r}")

        quest_marker = (
            "patch_text01",
            "text/quest_outline.mbe/000_Sheet1.csv",
        )
        quest_rows = documents[quest_marker]
        for row_id in QUEST_LAYOUT_FIXTURES:
            value = next(row[1] for row in quest_rows if row and row[0] == row_id)
            lines = normalized(value).split("\n")
            longest = max(map(len, lines))
            if len(lines) > 4 or longest > 48:
                issues.append(
                    f"quest_layout_budget {row_id}: lines={len(lines)}; longest={longest}"
                )

        farm_markers = [
            (
                "patch_text01",
                "text/item_explanation.mbe/000_Sheet1.csv",
                MAIN_FARM_DECOR_IDS,
            ),
            (
                "addcont_05_text01",
                "text/item_explanation_dlc05.mbe/000_Sheet1.csv",
                ["23002"],
            ),
            (
                "addcont_07_text01",
                "text/item_explanation_dlc07.mbe/000_Sheet1.csv",
                ["23001"],
            ),
        ]
        for package, relative, row_ids in farm_markers:
            farm_rows = documents[(package, relative)]
            for row_id in row_ids:
                value = next(row[1] for row in farm_rows if row and row[0] == row_id)
                lines = normalized(value).split("\n")
                longest = max(map(len, lines))
                if len(lines) > 2 or longest > 39:
                    issues.append(
                        f"digifarm_layout_budget {package}:{row_id}: "
                        f"lines={len(lines)}; longest={longest}"
                    )

        # app_text01 is an ignored local extraction. Its actual packaged tables
        # are checked by verify_release_payload_v114 against the guarded overlay.
        files = sorted(
            path for path in CSV_ROOT.glob("*_text01/**/*.csv")
            if path.relative_to(CSV_ROOT).parts[0] != "app_text01"
        )
        if not files:
            raise RuntimeError("no *_text01 CSV files found")

        rows_scanned = 0
        display_cells_scanned = 0
        for path in files:
            package = path.relative_to(CSV_ROOT).parts[0]
            relative = path.relative_to(CSV_ROOT / package).as_posix()
            marker = (package, relative)
            rows = documents.get(marker)
            if rows is None:
                rows = read_rows(path)
                documents[marker] = rows
            for row_number, row in enumerate(rows[1:], 2):
                rows_scanned += 1
                display = display_value(relative, row)
                if display is None:
                    continue
                column, value = display
                display_cells_scanned += 1
                label = f"{package}/{relative}:{row_number}:{column + 1}"
                common_checks = (
                    ("replacement_character", "\ufffd" in value),
                    ("embedded_bom", "\ufeff" in value),
                    (
                        "control_character",
                        any(ord(char) < 32 and char not in "\t\r\n" for char in value),
                    ),
                    ("mojibake", looks_like_mojibake(value)),
                )
                for issue_name, found in common_checks:
                    if found:
                        issues.append(f"{issue_name} {label}: {context(value)!r}")
                for issue_name, pattern in DISPLAY_FORBIDDEN:
                    if pattern.search(value):
                        issues.append(f"{issue_name} {label}: {context(value)!r}")

                is_dialogue = relative.startswith("message/") or relative == (
                    "text/digitter_message.mbe/000_Sheet1.csv"
                )
                if is_dialogue:
                    for issue_name, pattern in DIALOGUE_FORBIDDEN:
                        if pattern.search(value):
                            issues.append(f"{issue_name} {label}: {context(value)!r}")

                is_skill_name = relative.startswith("text/") and "skill_name" in relative
                if is_skill_name and value.strip() == "Исцелять":
                    issues.append(f"verb_as_skill_name {label}: {context(value)!r}")

        if rows_scanned == 0 or display_cells_scanned == 0 or not FIXTURES:
            raise RuntimeError(
                "audit scanned an empty dataset "
                f"(rows={rows_scanned}, display={display_cells_scanned}, fixtures={len(FIXTURES)})"
            )
    except RuntimeError as error:
        print(f"Regression audit infrastructure error: {error}", file=sys.stderr)
        return 2

    print("Reported localization regression audit v165")
    print(
        "fixture_assertions="
        f"{len(FIXTURES) + len(SIDE_NPC_TRANSFORMS) + len(CHAT_DIGILINE_TRANSFORMS) + len(PROFILE_UPDATES) + len(DLC_UPDATES) + len(FINAL_CROSSCHECK_TRANSFORMS)}"
    )
    print(f"csv_files_scanned={len(documents)}")
    print(f"csv_rows_scanned={rows_scanned}")
    print(f"display_cells_scanned={display_cells_scanned}")
    print(f"issues={len(issues)}")
    if issues:
        for issue in issues[:100]:
            print(f"ERROR: {issue}", file=sys.stderr)
        if len(issues) > 100:
            print(f"ERROR: ... and {len(issues) - 100} more issue(s)", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
