# FrankPhoto Subtitle Service (собственный бесплатный сервер субтитров)

Этот микросервис запускает бесплатную open-source модель **faster-whisper** для автоматического создания текстовых субтитров (WebVTT) из видео без платных API-ключей OpenAI.

> Перевод уже готовых или загруженных субтитров (`.vtt` / `.srt`) работает **прямо внутри основного бота FrankPhoto** без этого микросервиса. Этот микросервис нужен только для автоматического распознавания речи из видео без субтитров.

## Бесплатный запуск на Hugging Face Spaces (16 ГБ RAM, 0 ₽)
1. Создайте новый Space на [huggingface.co/spaces](https://huggingface.co/spaces) → выберите **Docker (Blank)** и бесплатный тариф **CPU basic (16GB RAM)**.
2. Загрузите 3 файла из папки `subtitle_service/`: `Dockerfile`, `requirements.txt`, `server.py`.
3. (Опционально) В настройках Space → **Variables and secrets** задайте `SUBTITLE_SERVICE_TOKEN` (придумайте любой секретный пароль).
4. После сборки скопируйте URL вашего Space (например, `https://yourname-frankphoto-subs.hf.space`).
5. В Render (сервис `telegram_photobot`) → **Environment** добавьте:
   - `FRANKPHOTO_SUBTITLE_SERVICE_URL=https://yourname-frankphoto-subs.hf.space`
   - `FRANKPHOTO_SUBTITLE_SERVICE_TOKEN=<ваш пароль, если задавали>`

Готово — FrankPhoto начнёт автоматически создавать и переводить текстовые субтитры для любых видео через ваш собственный сервер.
