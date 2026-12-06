from typing import Any

from app.infrastructure.i18n import DEFAULT_LANGUAGE, translate

TEXTS: dict[str, dict[str, str]] = {
    "notifDrawTitle": {
        "en": "The draw has taken place",
        "ru": "Жеребьёвка проведена",
        "kk": "Жеребе өткізілді",
    },
    "notifDrawBody": {
        "en": "Pairs are ready in {group}. Open the exchange to meet your recipient.",
        "ru": "Пары в группе «{group}» распределены. Узнайте, кому вы дарите подарок!",
        "kk": "«{group}» тобында жұптар анықталды. Кімге сыйлық беретініңізді көріңіз!",
    },
    "notifDrawFailedTitle": {
        "en": "The scheduled draw didn't happen",
        "ru": "Запланированная жеребьёвка не состоялась",
        "kk": "Жоспарланған жеребе өтпеді",
    },
    "notifDrawFailedBody": {
        "en": "{group}: {reason}",
        "ru": "«{group}»: {reason}",
        "kk": "«{group}»: {reason}",
    },
    "notifMessageTitle": {
        "en": "New anonymous message",
        "ru": "Новое анонимное сообщение",
        "kk": "Жаңа құпия хабарлама",
    },
    "notifMessageFromGiverBody": {
        "en": "Your Secret Giver wrote to you in {group}.",
        "ru": "Ваш Тайный Санта написал вам в группе «{group}».",
        "kk": "«{group}» тобында Құпия Аяз Атаңыз сізге хабарлама жазды.",
    },
    "notifMessageFromRecipientBody": {
        "en": "Your recipient replied in {group}.",
        "ru": "Ваш получатель ответил в группе «{group}».",
        "kk": "«{group}» тобында сыйлық алушыңыз жауап жазды.",
    },
    "notifDeliveryTitle": {
        "en": "Gift Day is approaching",
        "ru": "Скоро день вручения подарков",
        "kk": "Сыйлық тапсыру күні жақындады",
    },
    "notifDeliveryBody": {
        "en": "{group} gift delivery is in {days} day(s).",
        "ru": "До вручения подарков в «{group}» осталось дн.: {days}.",
        "kk": "«{group}» тобында сыйлық тапсыруға {days} күн қалды.",
    },
    "notifDeliveryTodayBody": {
        "en": "Today is Gift Day in {group}!",
        "ru": "Сегодня день вручения подарков в «{group}»!",
        "kk": "Бүгін «{group}» тобында сыйлық тапсыру күні!",
    },
    "notifRevealTitle": {
        "en": "Pairs revealed",
        "ru": "Пары раскрыты",
        "kk": "Жұптар ашылды",
    },
    "notifClosedTitle": {
        "en": "Group closed",
        "ru": "Группа закрыта",
        "kk": "Топ жабылды",
    },
    "notifClosedBody": {
        "en": "The organizer closed {group}. Thanks for taking part!",
        "ru": "Организатор закрыл группу «{group}». Спасибо за участие!",
        "kk": "Ұйымдастырушы «{group}» тобын жапты. Қатысқаныңызға рахмет!",
    },
    "notifRevealBody": {
        "en": "Everyone can now see who gave what to whom in {group}.",
        "ru": "В группе «{group}» раскрыто, кто кому подарил подарок.",
        "kk": "«{group}» тобында кімнің кімге сыйлық бергені ашылды.",
    },
}


class _SafeDict(dict):
    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


def keys_for(kind: str, params: dict[str, Any]) -> tuple[str, str]:
    if kind == "draw":
        return "notifDrawTitle", "notifDrawBody"
    if kind == "draw_failed":
        return "notifDrawFailedTitle", "notifDrawFailedBody"
    if kind == "message":
        from_giver = params.get("fromRole") == "giver"
        return "notifMessageTitle", "notifMessageFromGiverBody" if from_giver else "notifMessageFromRecipientBody"
    if kind == "delivery":
        return "notifDeliveryTitle", "notifDeliveryTodayBody" if params.get("days") == 0 else "notifDeliveryBody"
    if kind == "reveal":
        return "notifRevealTitle", "notifRevealBody"
    if kind == "closed":
        return "notifClosedTitle", "notifClosedBody"
    raise ValueError(f"unknown notification kind {kind}")


def render(kind: str, params: dict[str, Any], language: str) -> tuple[str, str, str, str]:
    title_key, body_key = keys_for(kind, params)
    values = dict(params)
    if kind == "draw_failed":
        values["reason"] = translate(str(params.get("reason", "")), language, params.get("reasonParams") or {})

    def text(key: str) -> str:
        entry = TEXTS[key]
        return (entry.get(language) or entry[DEFAULT_LANGUAGE]).format_map(_SafeDict(values))

    return title_key, body_key, text(title_key), text(body_key)
