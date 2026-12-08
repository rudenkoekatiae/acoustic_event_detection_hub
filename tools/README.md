# Acoustic Event Detection Hub - інструменти

## Стан проєкту

| Етап | Що зроблено | Де |
|---|---|---|
| 1-4 | PDM-мікрофон, DMA, препроцесинг і модель DEEPCRAFT (baby cry starter) | `proj_cm55/audio.c`, `proj_cm55/model/` |
| 5 | Поріг 85%, підтвердження 2 виходами, cooldown | `proj_cm55/alert_logic.c` |
| 6 | Сповіщення: рядок `ALERT {json}` в UART, міст до Telegram | `proj_cm55/alert_notify.c`, `tools/bot/` |
| Дані | ESC-50 + UrbanSound8K → 1 с вікна 16 кГц для DEEPCRAFT Studio | `tools/datasets/` |

Формат аларму з плати:

```
ALERT {"label":"baby_cry","class_id":1,"prob":0.93}
```

## Датасети

```
pip install -r datasets/requirements.txt
cd datasets
python download_esc50.py --out data/raw
python prepare_datasets.py --esc50 data/raw/ESC-50-master --us8k data/raw/UrbanSound8K --out data/processed
python extract_features.py --data data/processed --out data/features.npz
```

UrbanSound8K треба завантажити вручну (https://urbansounddataset.weebly.com/urbansound8k.html) і розпакувати в `data/raw/UrbanSound8K`. Без нього можна запускати лише з `--esc50`.

Класи (`datasets/classes.py`):

| Клас | ESC-50 | UrbanSound8K |
|---|---|---|
| `unlabelled` (фон) | решта категорій | решта категорій |
| `baby_cry` | crying_baby | - |
| `glass_breaking` | glass_breaking | - |
| `siren` | siren | siren |
| `water_leak` | water_drops, pouring_water | - |

Крику та витоку газу в цих датасетах немає - їх треба дозаписати бортовим мікрофоном через DEEPCRAFT Studio або взяти з іншого датасету і додати в `classes.py`.

Результат `data/processed/<split>/<class>/*.wav` + `.label` поруч з кожним файлом (формат DEEPCRAFT Studio) + `manifest.csv`. Спліти: ESC-50 fold 4 = val, fold 5 = test; UrbanSound8K fold 9 = val, fold 10 = test. Тихі вікна подійних класів відкидаються (`--silence-db`), фон обмежується `--background-ratio` відносно кількості подійних кліпів.

### Аугментація

`--augment` доповнює подійні класи **тільки в train** до розміру найбільшого подійного класу (але не більше ніж у `--augment-max-factor` = 4 рази). Кожне нове вікно: реальне train-вікно класу → зсув у часі (до `--aug-max-shift` 0.3 с, подія не обрізається більше ніж наполовину) → з імовірністю 0.5 pitch shift до ±`--aug-pitch` 1 півтон → змішування з випадковим train-фоном при SNR від `--aug-snr-min` 0 до `--aug-snr-max` 20 дБ. Файли `aug_*.wav` пишуться поруч з оригіналами, в `manifest.csv` колонка `augment` вказує джерело, фон і SNR. Val і test не змінюються.

```
python prepare_datasets.py --esc50 data/raw/ESC-50-master --out data/processed --augment
```

`features.npz` містить `log_mel` (N, 40, 63), `mfcc` (N, 13, 63), `y`, `split`, `classes` - для швидких експериментів поза DEEPCRAFT.

## Telegram-бот

1. Створити бота в @BotFather, скопіювати токен.
2. `cp bot/.env.example bot/.env` і вписати токен та COM-порт KitProg3.
3. Запуск:

```
pip install -r bot/requirements.txt
python bot/bot.py
```

4. У Telegram надіслати боту `/start`. Команди: `/start`, `/stop`, `/status`, `/test`.

Бот приймає аларми з двох джерел:
- UART (`SERIAL_PORT`) - поточна прошивка. Порт зайнятий ботом, тож термінал паралельно не відкрити.
- HTTP `POST /alert` з тим самим JSON (`HTTP_PORT`) - для майбутньої прошивки з Wi-Fi.

## Що далі

- Wi-Fi + TLS на платі: реалізувати HTTPS POST всередині `alert_notify_send()` (до Telegram Bot API або до `POST /alert` цього бота).
- Натренувати в DEEPCRAFT Studio модель на `data/processed` з усіма класами і замінити `proj_cm55/model/model.c/.h`.
- `BACKGROUND_CLASS_ID` в `alert_logic.c` має збігатися з індексом `unlabelled` у новій моделі.
