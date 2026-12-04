"""Story encounters and the residents of optional rooms."""
from .config import CACHE_OFFSET, EPILOGUE_ROOM, RIFT_ROUTES, SECRET_LEVEL
from .quests import RELICS

STORY = {
    18: (("Сверщица", "У пропуска два владельца и ни одной оригинальной копии.",
          "Чья подпись вторая?", "На свету видны следы лапы. Кажется, подписывали в спешке."),
         ("Verifier", "The pass has two owners and no original copy.", "Whose signature is second?",
          "Hold it to the light and you'll see a pawprint. Someone signed in a hurry.")),
    61: (("Стекольщик", "Я чинил окна, пока сквозь них не начали проваливаться целые истории.",
          "Как найти такие окна?", "Присмотрись к рамам на фоне. У некоторых есть опора, хотя они висят в темноте."),
         ("Glazier", "I fixed windows until whole stories started falling through them.", "How do I find them?",
          "Look at the frames in the background. Some can hold your weight, even in the dark.")),
    6: (("Смотритель", "Резонатор посылал сигнал наружу, пока Ядро не отключило приёмник.",
         "Кого он звал?", "Тебя. Его последнее письмо всё ещё ждёт в очереди."),
        ("Caretaker", "The Resonator broadcast until the Core shut off the receiver.",
         "Who was it calling?", "You. Its last letter is still in the outbox.")),
    26: (("Проводница", "Твой пропуск старше самого архива.",
          "Кто выдал пропуск?", "Подпись твоя. Посмотри, как автор нарисовал хвост вместо росчерка."),
         ("Guide", "Your pass is older than the archive.", "Who issued it?",
          "You did. Look at the tail you drew instead of a signature.")),
    56: (("Хранитель кассет", "Я слышал все перезапуски. Ядро каждый раз звало кого-то одного.",
          "Кого оно искало?", "Другого хранителя. Того, кто остался бы даже без приказа."),
         ("Tape keeper", "I heard every reboot. The Core called the same name every time.",
          "Who was it looking for?", "Another keeper. Someone who would stay without being told.")),
    EPILOGUE_ROOM: (("Смотритель", "Я перенёс последнюю дискету поближе к выходу.",
                     "Можно вернуться в архив?", "Да. Ищи проход слева: у тебя ещё могут быть дела."),
                    ("Caretaker", "I moved the last tape closer to the exit.",
                     "Can I revisit the archive?", "Yes. Take the passage on the left.")),
}
CACHE = (
    (("Буфер", "Я охраняю коллекцию из одного кота. Большую бы не потянул.",
      "Как он здесь оказался?", "Ядро пометило его как временный файл. С тех пор прошло девять жизней."),
     ("Buffer", "I guard a collection of one cat. Anything bigger would be too much.",
      "How did it get here?", "The Core marked it as temporary. That was nine lives ago.")),
    (("Черновик", "В этой комнате хранятся письма, в которых никто не нажал «Отправить».",
      "Можно прочитать одно?", "На твоём написано: «Если вернёшься, я буду на той же платформе»."),
     ("Draft", "This room stores letters nobody sent.", "Can I read one?",
      "Yours says: 'If you come back, I'll be on the same platform.'")),
)
RIFT = (
    ("Эхо", "Я помню голос хранителя. Здесь звук пережил даже изображение.",
     "Почему запись оборвалась?", "Ядро выключило экран. Ты услышал то, что осталось за кадром."),
    ("Echo", "I remember the keeper's voice. Here the sound outlived the picture.",
     "Why did the recording stop?", "The Core turned off the screen. You heard what was left behind."),
)
HIDEOUT = (
    ("Дежурный кот", "Ты нашёл всех. Мы оставили свет включённым.",
     "И что вы теперь будете делать?", "Спать. У нас даже есть график: все одновременно."),
    ("Cat on duty", "You found everyone. We left the light on.",
     "What will you do now?", "Sleep. We even have a roster: all at once."),
)
RIFT_ENDS = frozenset(route[-1] for route in RIFT_ROUTES.values())


def encounter(room, russian):
    if room > CACHE_OFFSET:
        lines = CACHE[(room - CACHE_OFFSET) // 5 % len(CACHE)]
    elif room in RELICS and russian:
        return ("Архивист", RELICS[room][1], "Почему Ядро это сохранило?",
                "Оно не смогло найти исходную игру. Решило, что удалять последнюю копию нельзя.")
    elif room in RIFT_ENDS:
        lines = RIFT
    elif room == SECRET_LEVEL:
        lines = HIDEOUT
    else:
        lines = STORY.get(room)
    return lines[0 if russian else 1] if lines else None
