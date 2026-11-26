"""FSM-состояния для сценария загрузки и публикации фото."""

from aiogram.fsm.state import State, StatesGroup


class UploadStates(StatesGroup):
    """Состояния диалога загрузки фотографии."""

    waiting_for_photo = State()
    confirming_preview = State()
    waiting_for_caption = State()
