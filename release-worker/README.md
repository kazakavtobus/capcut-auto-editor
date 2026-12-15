# ТикТок Завод — планировщик релизов

Отдельный Worker для существующего бота. Не скачивает MP3, не использует ИИ, не требует платного тарифа. D1 содержит только ID сообщений, названия, даты и статусы. Напоминания с копией оригинального аудио и кнопками с 10:00 МСК, за день до релиза. Проверка каждые 10 минут, до 6 напоминаний за запуск. Если аудио удалено или копирование недоступно, отправляется текст. Не гарантируется строго однократная доставка при обрыве связи после успешной отправки Telegram.

## Установка (Cloudflare Workers Free)

1. В BotFather: /setprivacy → выбрать существующего бота → Disable. Если требуется, пере-добавить бота в группу. Не отзывать токен.
2. Установить Node.js LTS, открыть PowerShell в папке release-worker после скачивания репозитория.
3. Выполнить npx wrangler login, затем npx wrangler d1 create tiktok-zavod-releases. Вставить выданный database_id в wrangler.toml.
4. Выполнить npx wrangler d1 execute tiktok-zavod-releases --remote --file=schema.sql, затем npx wrangler deploy.
5. В Cloudflare в настройках Worker добавить переменные CHAT_ID (ID группы), OWNER_ID (Telegram ID Данила), BROTHER_ID (Telegram ID брата). Их можно выяснить через текущую конфигурацию программы и Telegram /id после подключения webhook; для первоначального получения user ID можно использовать временный getUpdates до установки webhook. Не передавать токен в чат.
6. Добавить секреты командами npx wrangler secret put BOT_TOKEN и npx wrangler secret put WEBHOOK_SECRET (случайная строка 32+ символов, A-Z a-z 0-9 _ -). Ввести значения локально. Webhook секрет нужен для защиты от поддельных запросов.
7. Подключить webhook из PowerShell. Ввести токен и секрет локально. Перед установкой проверить getWebhookInfo: если уже есть сторонний webhook, не заменять его без проверки, иначе другой обработчик перестанет получать обновления.

```powershell
$token = Read-Host 'Bot token'
$secret = Read-Host 'Webhook secret'
$url = Read-Host 'Worker URL (https://...workers.dev)'
$api = 'https://api.telegram.org/bot' + $token
Invoke-RestMethod -Uri "$api/getWebhookInfo"
# Только после проверки отсутствия другого webhook:
$body = @{url = ($url.TrimEnd('/') + '/telegram'); secret_token = $secret; allowed_updates = @('message','edited_message','callback_query'); max_connections = 1} | ConvertTo-Json
Invoke-RestMethod -Uri "$api/setWebhook" -Method Post -ContentType 'application/json' -Body $body
Remove-Variable token,secret,api,body
```

8. В вашей группе брат отправляет MP3 с подписью 23.12. Бот должен поставить ✅. /releases показывает запись. /id в группе показывает ID автора, если нужно дополнить настройки. Команды /tomorrow, /week, /overdue, /done, /help доступны владельцу и брату; изменение статусов — владельцу.
9. Для старых сообщений владелец отвечает на оригинальный MP3 командой /add 23.12.2026. Можно поменять дату через /date 23.12.2026, статус через /status done (или pending, working, cancelled). Год без указания определяется по ближайшей будущей дате относительно исходной отправки для автоматической регистрации, относительно сегодняшней даты для ручных команд. Для прошедших дат указывать год явно.
10. Для теста отправить MP3 с завтрашней датой после 10:00 МСК и проверить получение напоминания на ближайшем cron. До 10:00 дождаться планового времени. Cron может активироваться не сразу после деплоя.

## Совместимость с десктопом
telegram_delivery.py отправляет видео через sendDocument: это совместимо с webhook. Функция discover() использует getUpdates: после подключения webhook автоматический поиск чатов через неё не будет работать. Уже сохранённый Chat ID и обычная выгрузка не затрагиваются. Не вызывайте deleteWebhook ради поиска чатов.

## Тесты
node --test worker.test.mjs

Cloudflare Free имеет ограничения; не включать Workers Paid. Если лимит бесплатного плана исчерпан, обработка может остановиться до обновления лимита. Проверить права бота и настройки чата перед боевым использованием.
