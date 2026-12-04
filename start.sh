#!/bin/sh
cd "$(dirname "$0")"
command -v python >/dev/null 2>&1 || { echo "Устанавливаю python..."; pkg install -y python; }
echo "Устанавливаю библиотеки (они уже лежат в папке packages)..."
if python -m pip install -q --no-index --find-links packages pyTelegramBotAPI; then
  echo "Библиотеки установлены из архива."
else
  echo "Локальные пакеты не подошли, качаю из интернета..."
  python -m pip install -r requirements.txt -q || { echo "Ошибка установки библиотек. Проверь интернет."; exit 1; }
fi
echo "Запускаю бота. Не закрывай окно/сессию, пока бот должен быть онлайн!"
python bot.py
