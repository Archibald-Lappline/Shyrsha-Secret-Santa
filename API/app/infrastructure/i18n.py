from typing import Any

SUPPORTED_LANGUAGES: tuple[str, ...] = ("en", "ru", "kk")

DEFAULT_LANGUAGE = "en"

MESSAGES: dict[str, dict[str, str]] = {
    "not_authenticated": {
        "en": "Authentication required.",
        "ru": "Требуется авторизация.",
        "kk": "Авторизация қажет.",
    },
    "invalid_token": {
        "en": "Your session is invalid or has expired. Please sign in again.",
        "ru": "Сессия недействительна или истекла. Войдите снова.",
        "kk": "Сессия жарамсыз немесе мерзімі өтті. Қайта кіріңіз.",
    },
    "forbidden": {
        "en": "You don't have access to this action.",
        "ru": "У вас нет доступа к этому действию.",
        "kk": "Бұл әрекетке рұқсатыңыз жоқ.",
    },
    "not_found": {"en": "Not found.", "ru": "Не найдено.", "kk": "Табылмады."},
    "method_not_allowed": {
        "en": "Method not allowed.",
        "ru": "Метод не поддерживается.",
        "kk": "Бұл әдіске рұқсат жоқ.",
    },
    "http_error": {"en": "Request failed.", "ru": "Ошибка запроса.", "kk": "Сұраныс қатесі."},
    "validation_error": {
        "en": "Some fields are filled in incorrectly.",
        "ru": "Некоторые поля заполнены неверно.",
        "kk": "Кейбір өрістер қате толтырылған.",
    },
    "internal_error": {
        "en": "Something went wrong. Please try again later.",
        "ru": "Что-то пошло не так. Попробуйте позже.",
        "kk": "Бірдеңе дұрыс болмады. Кейінірек қайталап көріңіз.",
    },
    "service_unavailable": {
        "en": "The service is temporarily unavailable.",
        "ru": "Сервис временно недоступен.",
        "kk": "Қызмет уақытша қолжетімсіз.",
    },
    "rate_limited": {
        "en": "Too many requests. Try again in {seconds} s.",
        "ru": "Слишком много запросов. Повторите через {seconds} с.",
        "kk": "Сұраныстар тым көп. {seconds} секундтан кейін қайталаңыз.",
    },
    "url_invalid": {
        "en": "Links must start with http:// or https://.",
        "ru": "Ссылка должна начинаться с http:// или https://.",
        "kk": "Сілтеме http:// немесе https:// деп басталуы керек.",
    },
    "password_incorrect": {
        "en": "Wrong password.",
        "ru": "Неверный пароль.",
        "kk": "Құпиясөз қате.",
    },
    "account_in_active_exchange": {
        "en": "You can't delete your account during an exchange in progress: {groups}. "
        "Wait until the pairs are revealed.",
        "ru": "Нельзя удалить аккаунт, пока идёт обмен: {groups}. Дождитесь раскрытия пар.",
        "kk": "Алмасу жүріп жатқанда аккаунтты жою мүмкін емес: {groups}. Жұптар ашылғанша күтіңіз.",
    },
    "account_organizes_groups": {
        "en": "You organize groups that other people have joined: {groups}. Delete them first.",
        "ru": "Вы организатор групп, в которых есть другие участники: {groups}. Сначала удалите эти группы.",
        "kk": "Сіз басқа қатысушылары бар топтардың ұйымдастырушысысыз: {groups}. Алдымен оларды жойыңыз.",
    },
    "reveal_needs_draw": {
        "en": "The pairs can only be revealed after the draw.",
        "ru": "Раскрыть пары можно только после жеребьёвки.",
        "kk": "Жұптарды жеребеден кейін ғана ашуға болады.",
    },
    "already_revealed": {
        "en": "The pairs are already revealed.",
        "ru": "Пары уже раскрыты.",
        "kk": "Жұптар әлдеқашан ашылған.",
    },
    "close_needs_reveal": {
        "en": "Reveal the pairs before closing the group.",
        "ru": "Перед закрытием группы раскройте пары.",
        "kk": "Топты жабу алдында жұптарды ашыңыз.",
    },
    "group_closed": {
        "en": "This group is closed: nothing can be changed any more.",
        "ru": "Группа закрыта: изменить уже ничего нельзя.",
        "kk": "Топ жабылған: енді ештеңені өзгерту мүмкін емес.",
    },
    "email_code_invalid": {
        "en": "Incorrect code. Attempts left: {attemptsLeft}.",
        "ru": "Неверный код. Осталось попыток: {attemptsLeft}.",
        "kk": "Код қате. Қалған әрекеттер: {attemptsLeft}.",
    },
    "email_code_expired": {
        "en": "The code has expired. Request a new one.",
        "ru": "Срок действия кода истёк. Запросите новый.",
        "kk": "Кодтың мерзімі өтті. Жаңасын сұраңыз.",
    },
    "email_code_attempts": {
        "en": "Too many attempts. Request a new code.",
        "ru": "Слишком много попыток. Запросите новый код.",
        "kk": "Әрекеттер тым көп. Жаңа код сұраңыз.",
    },
    "email_code_cooldown": {
        "en": "You can request a new code in {seconds} s.",
        "ru": "Новый код можно запросить через {seconds} с.",
        "kk": "Жаңа кодты {seconds} секундтан кейін сұрауға болады.",
    },
    "email_not_verified": {
        "en": "Confirm your email first: enter the code we sent you.",
        "ru": "Сначала подтвердите почту: введите код из письма.",
        "kk": "Алдымен поштаңызды растаңыз: хаттағы кодты енгізіңіз.",
    },
    "email_send_failed": {
        "en": "Could not send the email. Try again later.",
        "ru": "Не удалось отправить письмо. Попробуйте позже.",
        "kk": "Хатты жіберу мүмкін болмады. Кейінірек қайталаңыз.",
    },
    "email_taken": {
        "en": "An account with this email already exists. Sign in instead.",
        "ru": "Аккаунт с этой почтой уже существует. Войдите в него.",
        "kk": "Бұл поштамен аккаунт бар. Соған кіріңіз.",
    },
    "password_weak": {
        "en": "The password must be at least 8 characters and contain letters and digits.",
        "ru": "Пароль должен быть не короче 8 символов и содержать буквы и цифры.",
        "kk": "Құпиясөз кемінде 8 таңбадан тұрып, әріптер мен сандарды қамтуы керек.",
    },
    "invalid_credentials": {
        "en": "Wrong email or password.",
        "ru": "Неверная почта или пароль.",
        "kk": "Пошта немесе құпиясөз қате.",
    },
    "login_locked": {
        "en": "Too many failed attempts. Try again in {seconds} s.",
        "ru": "Слишком много неудачных попыток. Повторите через {seconds} с.",
        "kk": "Сәтсіз әрекеттер тым көп. {seconds} секундтан кейін қайталаңыз.",
    },
    "password_not_set": {
        "en": "This account signs in with Telegram.",
        "ru": "Этот аккаунт входит через Telegram.",
        "kk": "Бұл аккаунт Telegram арқылы кіреді.",
    },
    "telegram_login_expired": {
        "en": "The Telegram sign-in link has expired. Start again.",
        "ru": "Ссылка для входа через Telegram устарела. Начните заново.",
        "kk": "Telegram арқылы кіру сілтемесінің мерзімі өтті. Қайта бастаңыз.",
    },
    "telegram_login_cancelled": {
        "en": "Sign-in was cancelled in Telegram.",
        "ru": "Вход отменён в Telegram.",
        "kk": "Кіру Telegram-да тоқтатылды.",
    },
    "name_required": {
        "en": "Enter your name to create a profile.",
        "ru": "Укажите имя, чтобы создать профиль.",
        "kk": "Профиль жасау үшін атыңызды енгізіңіз.",
    },
    "telegram_not_configured": {
        "en": "Telegram login is not configured.",
        "ru": "Вход через Telegram не настроен.",
        "kk": "Telegram арқылы кіру бапталмаған.",
    },
    "refresh_invalid": {
        "en": "Your session has expired. Please sign in again.",
        "ru": "Сессия истекла. Войдите снова.",
        "kk": "Сессия мерзімі өтті. Қайта кіріңіз.",
    },
    "avatar_invalid": {
        "en": "Upload a PNG, JPEG, WEBP or GIF image up to {max_mb} MB.",
        "ru": "Загрузите изображение PNG, JPEG, WEBP или GIF размером до {max_mb} МБ.",
        "kk": "Көлемі {max_mb} МБ-қа дейінгі PNG, JPEG, WEBP немесе GIF суретін жүктеңіз.",
    },
    "group_not_found": {"en": "Group not found.", "ru": "Группа не найдена.", "kk": "Топ табылмады."},
    "not_group_member": {
        "en": "You are not a member of this group.",
        "ru": "Вы не участник этой группы.",
        "kk": "Сіз бұл топтың мүшесі емессіз.",
    },
    "organizer_only": {
        "en": "Only the organizer can do this.",
        "ru": "Это может сделать только организатор.",
        "kk": "Мұны тек ұйымдастырушы жасай алады.",
    },
    "group_not_open": {
        "en": "The draw has already taken place, so the group can no longer be changed.",
        "ru": "Жеребьёвка уже прошла — группу больше нельзя изменить.",
        "kk": "Жеребе өткізіліп қойған — топты енді өзгерту мүмкін емес.",
    },
    "group_full": {
        "en": "The group is full (maximum {max} participants).",
        "ru": "Группа заполнена (максимум {max} участников).",
        "kk": "Топ толы (ең көбі {max} қатысушы).",
    },
    "invite_invalid": {
        "en": "Invite code not found.",
        "ru": "Код приглашения не найден.",
        "kk": "Шақыру коды табылмады.",
    },
    "already_member": {
        "en": "You are already in this group.",
        "ru": "Вы уже состоите в этой группе.",
        "kk": "Сіз бұл топтасыз.",
    },
    "join_after_draw": {
        "en": "The draw in this group has already taken place, so joining is closed.",
        "ru": "В этой группе жеребьёвка уже прошла, вступить нельзя.",
        "kk": "Бұл топта жеребе өткізіліп қойған, қосылу жабық.",
    },
    "dates_invalid": {
        "en": "The draw date can't be in the past, and the gift day can't be earlier than the draw.",
        "ru": "Дата жеребьёвки не может быть в прошлом, а дата вручения — раньше жеребьёвки.",
        "kk": "Жеребе күні өткен күн бола алмайды, ал сыйлық тапсыру күні жеребеден ерте болмауы керек.",
    },
    "exception_invalid": {
        "en": "Choose two different members of the group.",
        "ru": "Выберите двух разных участников группы.",
        "kk": "Топтың екі түрлі мүшесін таңдаңыз.",
    },
    "exception_exists": {
        "en": "This exception already exists.",
        "ru": "Такое исключение уже есть.",
        "kk": "Мұндай ерекшелік бар.",
    },
    "exception_not_found": {
        "en": "Exception not found.",
        "ru": "Исключение не найдено.",
        "kk": "Ерекшелік табылмады.",
    },
    "member_not_found": {
        "en": "Participant not found.",
        "ru": "Участник не найден.",
        "kk": "Қатысушы табылмады.",
    },
    "organizer_cannot_leave": {
        "en": "The organizer can't leave the group.",
        "ru": "Организатор не может покинуть группу.",
        "kk": "Ұйымдастырушы топтан шыға алмайды.",
    },
    "wishlist_item_not_found": {
        "en": "Wish list item not found.",
        "ru": "Пункт списка желаний не найден.",
        "kk": "Тілектер тізімінің элементі табылмады.",
    },
    "wishlist_forbidden": {
        "en": "You can only see your own wish list and your recipient's.",
        "ru": "Можно смотреть только свой список желаний и список своего получателя.",
        "kk": "Тек өз тілектер тізіміңізді және алушыңыздың тізімін көре аласыз.",
    },
    "wishlist_too_many_items": {
        "en": "A wish list can have at most {max} items.",
        "ru": "В списке желаний может быть не больше {max} пунктов.",
        "kk": "Тілектер тізімінде {max} элементтен артық болмауы керек.",
    },
    "raffle_need_at_least_two": {
        "en": "A draw needs at least 2 participants.",
        "ru": "Для жеребьёвки нужно минимум 2 участника.",
        "kk": "Жеребе үшін кемінде 2 қатысушы қажет.",
    },
    "raffle_no_valid_recipient": {
        "en": "Because of the exceptions, {name} has no one to give a gift to. Remove some of their exceptions.",
        "ru": "Из-за исключений участнику {name} некому дарить подарок. Уберите часть его исключений.",
        "kk": "Ерекшеліктерге байланысты {name} ешкімге сыйлық бере алмайды. Оның кейбір ерекшеліктерін алып тастаңыз.",
    },
    "raffle_exceptions_conflict": {
        "en": "A draw isn't possible with the current exceptions: there is no way for everyone to give and "
        "receive exactly one gift. Remove some exceptions or invite more participants.",
        "ru": "С текущими исключениями жеребьёвка невозможна: нельзя распределить пары так, чтобы каждый "
        "дарил и получал ровно один подарок. Уберите часть исключений или пригласите больше участников.",
        "kk": "Қазіргі ерекшеліктермен жеребе өткізу мүмкін емес: әркім дәл бір сыйлық беріп, дәл бір "
        "сыйлық алатындай бөлу мүмкін емес. Кейбір ерекшеліктерді алып тастаңыз немесе көбірек қатысушы шақырыңыз.",
    },
    "draw_in_progress": {
        "en": "The draw is already in progress.",
        "ru": "Жеребьёвка уже идёт.",
        "kk": "Жеребе өткізіліп жатыр.",
    },
    "already_drawn": {
        "en": "The draw has already taken place.",
        "ru": "Жеребьёвка уже проведена.",
        "kk": "Жеребе өткізіліп қойған.",
    },
    "draw_not_done": {
        "en": "The draw hasn't taken place yet.",
        "ru": "Жеребьёвка ещё не проведена.",
        "kk": "Жеребе әлі өткізілген жоқ.",
    },
    "draw_date_not_reached": {
        "en": "The scheduled draw date hasn't come yet.",
        "ru": "Запланированная дата жеребьёвки ещё не наступила.",
        "kk": "Жоспарланған жеребе күні әлі келген жоқ.",
    },
    "not_giver": {
        "en": "You don't have a recipient in this group.",
        "ru": "У вас нет получателя в этой группе.",
        "kk": "Бұл топта сіздің алушыңыз жоқ.",
    },
    "not_recipient": {
        "en": "No one is giving you a gift in this group.",
        "ru": "В этой группе вам никто не дарит подарок.",
        "kk": "Бұл топта сізге ешкім сыйлық бермейді.",
    },
    "not_revealed": {
        "en": "The pairs haven't been revealed yet.",
        "ru": "Пары ещё не раскрыты.",
        "kk": "Жұптар әлі ашылған жоқ.",
    },
    "pair_not_found": {"en": "Chat not found.", "ru": "Чат не найден.", "kk": "Чат табылмады."},
    "message_invalid": {
        "en": "A message must be 1 to {max} characters long.",
        "ru": "Сообщение должно содержать от 1 до {max} символов.",
        "kk": "Хабарлама 1-ден {max} таңбаға дейін болуы керек.",
    },
    "notification_not_found": {
        "en": "Notification not found.",
        "ru": "Уведомление не найдено.",
        "kk": "Хабарландыру табылмады.",
    },
    "push_not_configured": {
        "en": "Push notifications are not configured on the server.",
        "ru": "Push-уведомления не настроены на сервере.",
        "kk": "Push-хабарландырулар серверде бапталмаған.",
    },
}


class _SafeDict(dict):
    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


def pick_language(header: str | None, default: str = DEFAULT_LANGUAGE) -> str:
    if not header:
        return default
    weighted: list[tuple[float, int, str]] = []
    for index, part in enumerate(header.split(",")):
        piece = part.strip()
        if not piece:
            continue
        tag, _, params = piece.partition(";")
        quality = 1.0
        if params.strip().startswith("q="):
            try:
                quality = float(params.strip()[2:])
            except ValueError:
                quality = 0.0
        primary = tag.strip().lower().split("-")[0]
        weighted.append((-quality, index, primary))
    for _, _, primary in sorted(weighted):
        if primary in SUPPORTED_LANGUAGES:
            return primary
    return default


def translate(code: str, lang: str, params: dict[str, Any] | None = None) -> str:
    entry = MESSAGES.get(code)
    if entry is None:
        return code
    template = entry.get(lang) or entry[DEFAULT_LANGUAGE]
    return template.format_map(_SafeDict({k: v for k, v in (params or {}).items()}))
