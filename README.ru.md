# lfphys

[English](README.md) | **Русский**

[![Демо: ildar-idrisov.github.io/lfphys](https://img.shields.io/badge/%D0%B4%D0%B5%D0%BC%D0%BE-ildar--idrisov.github.io%2Flfphys-success)](https://ildar-idrisov.github.io/lfphys/?lang=ru)
[![Лицензия: lfphys Research Licence 1.0, некоммерческая](https://img.shields.io/badge/%D0%BB%D0%B8%D1%86%D0%B5%D0%BD%D0%B7%D0%B8%D1%8F-lfphys%20Research%201.0%20%C2%B7%20%D0%BD%D0%B5%D0%BA%D0%BE%D0%BC%D0%BC%D0%B5%D1%80%D1%87%D0%B5%D1%81%D0%BA%D0%B0%D1%8F-informational)](#лицензия-и-цитирование)

**Физика, которая считается у вас на глазах.** lfphys — физический движок и интерактивные визуализации на нём.
Здесь нет анимаций: картина двух щелей набирается частица за частицей, орбита поворачивается, радуга складывается,
потому что движок решил уравнения именно этого запуска. Рядом с каждым результатом запуск показывает свои проверки по
независимым эталонам: точным решениям, опубликованным таблицам, второму численному методу. Видно, насколько можно
доверять каждому числу.

**[▶ Открыть демонстрации](https://ildar-idrisov.github.io/lfphys/?lang=ru)**: записи настоящих запусков в браузере,
на русском и английском, ничего не нужно устанавливать. Чтобы считать вживую и менять всё, запустите lfphys на своём
компьютере ([быстрый старт](#быстрый-старт)).

**Почему по этому можно учить и исследовать**
* **В ядре только общепринятая физика.** Каждая функция ядра движка проверена точным решением или вторым, независимым
  методом; при каждом изменении проходят более 3000 автоматических тестов.
* **Ничего не скрыто.** Приближения и миры «что если» с изменённым законом всегда помечены — и в интерфейсе, и в
  документации.
* **Каждый запуск проверяет себя.** Рассчитанное значение ↔ эталон, с допуском, прямо на экране.
* **Воспроизводимость.** Каждый запуск и каждая запись называют свою версию и код, так что результат можно
  процитировать и повторить.
* **Для каждого уровня.** Материалы для школьников по программе (первая демонстрация готова, остальные готовятся),
  демонстрации из университетских курсов, ещё не изученные исследовательские постановки и свободные лаборатории, где
  опыт собираете вы.

Движок (пакет Python) держит раздельно три вида физики: **ядро** — только общепринятая физика, каждая функция проверена
аналитическим решением или вторым, независимым методом; **приближения, интерпретации и феноменологические модели**,
которыми физики широко пользуются, — каждая говорит, где расходится с ядром; **объявленные альтернативы** для миров «что
если». Визуализации открываются в браузере. В наборе 18 готовых **демонстраций** — от брошенного шарика, опыта Юнга и
радуги до тени вращающейся чёрной дыры — и 4 **лаборатории**, где сцену собираете вы, а мир рассчитывает её вживую.
У школьных и университетских демонстраций теперь три экрана: **Наблюдение** (запись с подписями о том, на что
смотреть), **Исследование** (ползунки по точкам, заранее рассчитанным движком, поэтому оно работает и на публичном
сайте) и **Лабораторная работа** (измерить приборами, заполнить таблицу, провести прямую и сверить с законом; есть
бланк для печати). Первые — школьное движение брошенного тела (s03, все три экрана) и двухщелевой опыт (u32,
Наблюдение и Исследование).

> Плеер говорит по-английски (по умолчанию) и по-русски: переключатель **EN | RU** в верхней строке каждой страницы
> меняет язык интерфейса, справки, названий сценариев и всех сообщений запуска. README каждой визуализации (ссылки в
> таблицах ниже) и руководство по серверу и плееру
> ([`visualizations/README.ru.md`](visualizations/README.ru.md)) есть на обоих языках.

<a href="docs/images/u42-m87.jpg"><img src="docs/images/u42-m87.jpg" width="49%" alt="u42: тень чёрной дыры Керра, посчитанная луч за лучом"></a>
<a href="docs/images/u44-rainbow.jpg"><img src="docs/images/u44-rainbow.jpg" width="49%" alt="u44: радуга и полоса Александра по точному ряду Ми"></a>

## Содержание

* [Быстрый старт](#быстрый-старт)
* [Демонстрации по аудиториям](#демонстрации-по-аудиториям): [Школа](#школа) · [Университет](#университет) · [Исследования](#исследования) · [Лаборатории](#лаборатории)
* [Что считается и как проверяется](#что-считается-и-как-проверяется)
* [Охват и планы](#охват-и-планы)
* [Документация](#документация)
* [Лицензия и цитирование](#лицензия-и-цитирование)

## Быстрый старт

```bash
git clone https://github.com/ildar-idrisov/lfphys.git
cd lfphys

# с видеокартой NVIDIA и NVIDIA Container Toolkit
docker compose -f visualizations/docker/docker-compose.yml up -d --build viz

# без видеокарты
docker compose -f visualizations/docker/docker-compose.yml --profile cpu up -d --build viz-cpu
```

Откройте <http://localhost:8479>. Начальная страница предлагает четыре аудитории: **Школа**, **Университет**,
**Исследования** и **Лаборатории**. Откройте одну, выберите сценарий в карточке демонстрации и нажмите
**▶ Рассчитать вживую**: откроется плеер, и мир будет считаться у вас на глазах; **⏺** считает его дальше, бегунок внизу
возвращает к любому моменту истории. Если у сценария есть сохранённая запись, **▷ Запись** сразу проигрывает её, ничего
не вычисляя. Лаборатория начинается кнопкой **▶ Начать**. Ваши запуски собраны на странице **Мои запуски** в верхней
строке.

| что нужно | |
|---|---|
| Docker | Docker Engine с плагином Compose v2 (`docker compose`) |
| диск | около 3,3 ГБ на образ; большую часть занимают библиотеки CUDA от NVIDIA из PyPI, нужные только для видеокарты. Записи запусков лежат в `visualizations/runs/`, квота — 5 ГБ; запуск, который не открывали 3 дня, удаляется, если не отмечен ☆ (срок задаётся на странице **Мои запуски**) |
| память | контейнеру сервера отведено не больше 6 ГБ, каждому идущему миру — не больше 60 % от этого. Лучше, чтобы на машине было от 8 ГБ памяти |
| процессор | каждый запуск считается в своём процессе в 2 потока; одновременно считают не больше трёх запусков |
| видеокарта (не обязательна) | NVIDIA с драйвером для CUDA 12 (версии 525 или новее) и [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html); сервер берёт одну карту — устройство 0 |

**С видеокартой и без.** Код и проверки в обоих случаях одни и те же, отличается только скорость. С видеокартой на неё
уходят тяжёлые ядра там, где это измеримо быстрее: распространение волны методом углового спектра, трассировщики лучей
u39 и u42, решатель уравнения Шрёдингера в 2D и 3D, решёточный метод Больцмана, парные силы молекулярной динамики,
решатель FDTD (например, ×26–29 для уравнения Шрёдингера на сетках 1024²–2048² и ×8–155 для течений —
`lfphys/README.md`, раздел «CPU and GPU»). Проверки всегда считаются в двойной точности. Без видеокарты большинство миров
всё равно идёт со своей скоростью по умолчанию. Заметнее всего разница в течениях p04: в сценарии с дорожкой Кармана
шаг занял 13 мс на 8-ядерном настольном процессоре и 0,19 мс на RTX 2080 Ti, так что без видеокарты дорожка
складывается примерно в 30 раз медленнее заданной скорости. Точный двухщелевой опыт r12 на любом устройстве считает
медленнее своей скорости по умолчанию, и картина складывается за несколько минут. Страница **⚙ Устройства**
(`/settings`) показывает, что где считается, и позволяет выбрать устройство и точность для каждого ядра.

**Настройки.** Не обязательны: свежий клон работает и без них. Скопируйте шаблон и поправьте его:

```bash
cp visualizations/docker/.env.example visualizations/docker/.env
```

* `UID`, `GID` — владелец клона (`id -u`, `id -g`), если это не 1000:1000: от его имени сервер пишет записи запусков в
  `visualizations/runs/`.
* `VIZ_PORT` — другой порт (по умолчанию 8479). `VIZ_PORT=127.0.0.1:8479` оставляет сервер доступным только с этой
  машины.
* `VIZ_CPUS` — ограничение процессора для контейнера (0 — без ограничения, по умолчанию).
* `LFPHYS_GPU_PCI` — на машине с несколькими видеокартами вставьте адрес шины карты 0 из
  `nvidia-smi --query-gpu=pci.bus_id --format=csv`: тогда движок откажется от любого другого устройства.

Сервер слушает все адреса машины, так что с других компьютеров локальной сети он открывается по
`http://<адрес этой машины>:8479`. Входа по паролю нет: кто дотянулся до порта, тот может запускать миры. Держите
сервер в доверенной сети или привяжите его к `127.0.0.1`, как выше.

**Остановить и запустить снова.**

```bash
docker compose -f visualizations/docker/docker-compose.yml stop viz         # или: stop viz-cpu
docker compose -f visualizations/docker/docker-compose.yml start viz        # или: start viz-cpu
docker compose -f visualizations/docker/docker-compose.yml --profile cpu down   # удалить контейнер
```

При остановке сервер приостанавливает запуски, и каждый мир сохраняет своё состояние; приостановленный запуск
продолжается с него, когда вы откроете его и нажмёте ⏺. После `down` записи остаются в `visualizations/runs/`. Пока вы
сами не остановили сервер, Docker поднимает его снова (в том числе после перезагрузки).

**Тесты и движок как библиотека.**

```bash
docker compose -f visualizations/docker/docker-compose.yml run --rm viz-test   # визуализации и сервер
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD":/lf -w /lf/lfphys lfphys-viz \
    python3 -m pytest -q -p no:cacheprovider                                  # движок
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD":/lf -e PYTHONPATH=/lf/lfphys lfphys-viz \
    python3 -c "from lfphys import registry; print(len(registry.catalogue()), 'modules')"
```

Исследовательский проект подключает движок как внешнюю библиотеку: `import lfphys`, а в `PYTHONPATH` — папка `lfphys/`
этого репозитория.

**Записи и публичный сайт.** Запись — это однажды сохранённый запуск сценария демонстрации: она проигрывается вперёд и
назад без вычислений. Сделать записи на своей машине (на процессоре; большинство миров — от секунд до двух минут,
точный двухщелевой опыт r12 — около 20 минут):

```bash
docker run --rm --memory=12g -e LFPHYS_NO_GPU=1 --user "$(id -u):$(id -g)" -v "$PWD":/lf -w /lf/visualizations \
    lfphys-viz python3 site/record.py --stale
```

Сервер отдаёт папку `visualizations/recordings/` (её нет в git): в карточке появляется **▷ Запись**, а
`http://localhost:8479/run?rec=<мир>/<запись>` открывает запись напрямую. `--stale` записывает только недостающее или
сделанное другим кодом. Когда публичный сайт опубликован, сервер без локальной копии проигрывает запись с него, но
только сделанную той же версией мира. Публичный сайт (GitHub Pages, `https://ildar-idrisov.github.io/lfphys/`) — тот же
плеер с этими записями, без вычислений: его собирает `visualizations/site/build.py`, а в сеть он выходит только тогда,
когда его опубликует автор. До этого каталог ниже называет записи каждого мира без ссылок, и они проигрываются на
локальном сервере; при публикации в `visualizations/site/site.json` ставится `"published": true`, и `site/readme.py`
добавляет ссылки «Смотреть на сайте». Та же команда строит и **атласы** экранов «Исследование» и «Лабораторная работа»
(заранее рассчитанные точки; для s03 и u32 — около минуты на каждый). Подробности (на английском):
[`visualizations/site/README.md`](visualizations/site/README.md).

## Демонстрации по аудиториям

Каждый мир относится ровно к одной аудитории (`AGENTS.md`, §3, правило 14). В карточке — снимок записанного запуска,
название визуализации (ссылка на её README с моделью, проверками и приближениями), что вы увидите, привязки
(университетские курсы; для исследований — изучаемый вопрос, помеченный как гипотеза, пока результат не воспроизведён, и
предшествующие работы), её записи и экраны «Наблюдение», «Исследование» и «Лабораторная работа» (со ссылками на
публичный сайт, когда он опубликован), число сценариев и та же тема на других уровнях. У каждой
аудитории указано и то, что для неё запланировано: школьный курс — по разделам, университетские и исследовательские
пункты — в свёрнутом списке под мирами. Локальный сервер считает любой сценарий вживую. Запись с пометкой
*(модифицированная физика)* показывает мир с намеренно изменённым законом; плеер помечает такой мир плашкой
**МОДИФИЦИРОВАННАЯ ФИЗИКА: …** в верхней строке. Раздел ниже собирается из реестра скриптом
`visualizations/site/readme.py`; правьте `VIZ` миров, а не этот текст.

<!-- BEGIN generated: catalogue (visualizations/site/readme.py); do not edit -->

### Школа

7–11 классы: обычный лабораторный опыт, рассчитанный движком, шаг за шагом.

**Готово: 19 из 46**

**Механика** · 5

| | |
|---|---|
| <a href="docs/images/s03_projectile.jpg"><img src="docs/images/s03_projectile.jpg" width="300" alt="s03: Движение тела, брошенного горизонтально и под углом к горизонту"></a> | **[s03 · Движение тела, брошенного горизонтально и под углом к горизонту](visualizations/s03_projectile/README.ru.md)**<br>Отпущенный шарик и шарик, брошенный горизонтально, падают на пол в один и тот же момент.<br>▷ Смотреть на сайте: [Два шарика в один момент: один отпущен, другой брошен горизонтально](https://ildar-idrisov.github.io/lfphys/run.html?rec=s03_projectile/independence&lang=ru) · [Лёгкий мяч при 20 м/с в воздухе и тот же бросок в вакууме](https://ildar-idrisov.github.io/lfphys/run.html?rec=s03_projectile/air&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s03_projectile&screen=watch&lang=ru) · [Исследование](https://ildar-idrisov.github.io/lfphys/run.html?demo=s03_projectile&screen=explore&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=s03_projectile&screen=lab&lang=ru)<br>Сценариев в плеере: 5 |
| <a href="docs/images/s04_circular_motion.jpg"><img src="docs/images/s04_circular_motion.jpg" width="300" alt="s04: Движение по окружности: конический маятник"></a> | **[s04 · Движение по окружности: конический маятник](visualizations/s04_circular_motion/README.ru.md)**<br>Перережьте нить — и шарик улетит по касательной, а не наружу.<br>▷ Смотреть на сайте: [Двадцать оборотов стального шарика при r = 0,20 м](https://ildar-idrisov.github.io/lfphys/run.html?rec=s04_circular_motion/turns&lang=ru) · [Двадцать оборотов деревянного шарика при r = 0,20 м](https://ildar-idrisov.github.io/lfphys/run.html?rec=s04_circular_motion/wood&lang=ru) · [Нить перерезана у отметки 90°](https://ildar-idrisov.github.io/lfphys/run.html?rec=s04_circular_motion/cut&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s04_circular_motion&screen=watch&lang=ru) · [Конический маятник](https://ildar-idrisov.github.io/lfphys/run.html?demo=s04_circular_motion&screen=cone&lang=ru) · [Перерезать нить](https://ildar-idrisov.github.io/lfphys/run.html?demo=s04_circular_motion&screen=cut&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=s04_circular_motion&screen=lab&lang=ru)<br>Сценариев в плеере: 5<br>Та же тема на других уровнях: [s12 · Маятник и пружина: затухание, вынужденные колебания, резонанс](visualizations/s12_oscillations/README.ru.md) (Школа); [s30 · Сила Ампера, электродвигатель, сила Лоренца](visualizations/s30_ampere_force/README.ru.md) (Школа) |
| <a href="docs/images/s08_simple_machines.jpg"><img src="docs/images/s08_simple_machines.jpg" width="300" alt="s08: Простые механизмы: рычаг, блоки и наклонная плоскость"></a> | **[s08 · Простые механизмы: рычаг, блоки и наклонная плоскость](visualizations/s08_simple_machines/README.ru.md)**<br>Показание динамометра рывком растёт, когда брусок трогается, а затем дрожит, пока брусок то останавливается, то проскальзывает.<br>▷ Смотреть на сайте: [Вверх по наклонной плоскости: дерево по дереву](https://ildar-idrisov.github.io/lfphys/run.html?rec=s08_simple_machines/pulled&lang=ru) · [Вверх по наклонной плоскости: дерево по войлоку](https://ildar-idrisov.github.io/lfphys/run.html?rec=s08_simple_machines/pulled_felt&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s08_simple_machines&screen=watch&lang=ru) · [Рычаг](https://ildar-idrisov.github.io/lfphys/run.html?demo=s08_simple_machines&screen=lever&lang=ru) · [Блоки](https://ildar-idrisov.github.io/lfphys/run.html?demo=s08_simple_machines&screen=pulleys&lang=ru) · [Наклонная плоскость](https://ildar-idrisov.github.io/lfphys/run.html?demo=s08_simple_machines&screen=incline&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=s08_simple_machines&screen=lab&lang=ru)<br>Сценариев в плеере: 8 |
| <a href="docs/images/s11_satellites.jpg"><img src="docs/images/s11_satellites.jpg" width="300" alt="s11: Тяготение и спутники: пушка Ньютона и первая космическая скорость"></a> | **[s11 · Тяготение и спутники: пушка Ньютона и первая космическая скорость](visualizations/s11_satellites/README.ru.md)**<br>С горы на Северном полюсе ядро, выпущенное со скоростью 7,9 км/с, облетает Землю и никогда не падает.<br>▷ Смотреть на сайте: [Пушка Ньютона на Северном полюсе: 4 км/с](https://ildar-idrisov.github.io/lfphys/run.html?rec=s11_satellites/cannon&lang=ru) · [Пушка на экваторе, выстрел на восток со скоростью 7,6 км/с](https://ildar-idrisov.github.io/lfphys/run.html?rec=s11_satellites/equator&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s11_satellites&screen=watch&lang=ru) · [Исследование](https://ildar-idrisov.github.io/lfphys/run.html?demo=s11_satellites&screen=explore&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=s11_satellites&screen=lab&lang=ru)<br>Сценариев в плеере: 13<br>Та же тема на других уровнях: [u34 · Орбиты и часы: ОТО и Ньютон](visualizations/u34_orbits/README.ru.md) (Университет); [p01 · Космос и гравитация](visualizations/p01_gravity/README.ru.md) (Лаборатории) |
| <a href="docs/images/s12_oscillations.jpg"><img src="docs/images/s12_oscillations.jpg" width="300" alt="s12: Маятник и пружина: затухание, вынужденные колебания, резонанс"></a> | **[s12 · Маятник и пружина: затухание, вынужденные колебания, резонанс](visualizations/s12_oscillations/README.ru.md)**<br>Два шара качаются рядом, и лёгкий затухает первым.<br>▷ Смотреть на сайте: [Стальной и деревянный шары, отпущенные рядом с 30°](https://ildar-idrisov.github.io/lfphys/run.html?rec=s12_oscillations/decay&lang=ru) · [Один и тот же шар, отпущенный рядом с 5°, 45° и 90°](https://ildar-idrisov.github.io/lfphys/run.html?rec=s12_oscillations/amplitudes&lang=ru) · [Вынужденные колебания во времени](https://ildar-idrisov.github.io/lfphys/run.html?rec=s12_oscillations/resonance&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s12_oscillations&screen=watch&lang=ru) · [Маятник](https://ildar-idrisov.github.io/lfphys/run.html?demo=s12_oscillations&screen=pendulum&lang=ru) · [Пружина](https://ildar-idrisov.github.io/lfphys/run.html?demo=s12_oscillations&screen=spring&lang=ru) · [Резонанс](https://ildar-idrisov.github.io/lfphys/run.html?demo=s12_oscillations&screen=resonance&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=s12_oscillations&screen=lab&lang=ru)<br>Сценариев в плеере: 9<br>Та же тема на других уровнях: [s04 · Движение по окружности: конический маятник](visualizations/s04_circular_motion/README.ru.md) (Школа); [s31 · Электромагнитная индукция: опыты Фарадея, правило Ленца, генератор](visualizations/s31_induction/README.ru.md) (Школа) |

**Электричество и магнетизм** · 9

| | |
|---|---|
| <a href="docs/images/s24_ohms_law.jpg"><img src="docs/images/s24_ohms_law.jpg" width="300" alt="s24: Закон Ома и сопротивление проволоки"></a> | **[s24 · Закон Ома и сопротивление проволоки](visualizations/s24_ohms_law/README.ru.md)**<br>Вдвое больше напряжение — вдвое больше ток, пока проволока не нагреется.<br>▷ Смотреть на сайте: [Константановая проволока при четырёх напряжениях](https://ildar-idrisov.github.io/lfphys/run.html?rec=s24_ohms_law/ohm&lang=ru) · [Латунная проволока нагревается](https://ildar-idrisov.github.io/lfphys/run.html?rec=s24_ohms_law/warm&lang=ru) · [Одна проволока 0,7 мм, две последовательно, две параллельно](https://ildar-idrisov.github.io/lfphys/run.html?rec=s24_ohms_law/pair&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s24_ohms_law&screen=watch&lang=ru) · [Ток и напряжение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s24_ohms_law&screen=explore&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=s24_ohms_law&screen=lab&lang=ru)<br>Сценариев в плеере: 8<br>Та же тема на других уровнях: [s25 · Последовательное, параллельное и смешанное соединения](visualizations/s25_connections/README.ru.md) (Школа); [s27 · ЭДС и внутреннее сопротивление элемента](visualizations/s27_emf_internal_resistance/README.ru.md) (Школа); [s46 · Колебательный контур, резонанс и трансформатор](visualizations/s46_oscillating_circuit/README.ru.md) (Школа); [s26 · Лампа в цепи](visualizations/s26_lamp_circuit/README.ru.md) (Школа); [u46 · Электроны в проводе: I = nqvA](visualizations/u46_electrons_in_wire/README.ru.md) (Университет); [r14 · Цепь в световую секунду: откуда лампа получает энергию](visualizations/r14_long_circuit/README.ru.md) (Исследования) |
| <a href="docs/images/s25_connections.jpg"><img src="docs/images/s25_connections.jpg" width="300" alt="s25: Последовательное, параллельное и смешанное соединения"></a> | **[s25 · Последовательное, параллельное и смешанное соединения](visualizations/s25_connections/README.ru.md)**<br>Два резистора по 1 МОм на 6 В: на каждом вольтметр показывает меньше 3 В.<br>▷ Смотреть на сайте: [Последовательно, затем параллельно: приборы переставляют](https://ildar-idrisov.github.io/lfphys/run.html?rec=s25_connections/story&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s25_connections&screen=watch&lang=ru) · [Соединения](https://ildar-idrisov.github.io/lfphys/run.html?demo=s25_connections&screen=explore&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=s25_connections&screen=lab&lang=ru)<br>Сценариев в плеере: 5<br>Та же тема на других уровнях: [s24 · Закон Ома и сопротивление проволоки](visualizations/s24_ohms_law/README.ru.md) (Школа); [s27 · ЭДС и внутреннее сопротивление элемента](visualizations/s27_emf_internal_resistance/README.ru.md) (Школа); [s46 · Колебательный контур, резонанс и трансформатор](visualizations/s46_oscillating_circuit/README.ru.md) (Школа); [s26 · Лампа в цепи](visualizations/s26_lamp_circuit/README.ru.md) (Школа); [u46 · Электроны в проводе: I = nqvA](visualizations/u46_electrons_in_wire/README.ru.md) (Университет); [r14 · Цепь в световую секунду: откуда лампа получает энергию](visualizations/r14_long_circuit/README.ru.md) (Исследования) |
| <a href="docs/images/s26_lamp_circuit.jpg"><img src="docs/images/s26_lamp_circuit.jpg" width="300" alt="s26: Лампа в цепи"></a> | **[s26 · Лампа в цепи](visualizations/s26_lamp_circuit/README.ru.md)**<br>Холодная лампа в первые миллисекунды берёт в четырнадцать раз больший ток.<br>▷ Смотреть на сайте: [Включение лампы с амперметром и вольтметром](https://ildar-idrisov.github.io/lfphys/run.html?rec=s26_lamp_circuit/warmup&lang=ru) · [Минута горения лампы: электроны в проводе](https://ildar-idrisov.github.io/lfphys/run.html?rec=s26_lamp_circuit/drift&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s26_lamp_circuit&screen=watch&lang=ru) · [Цепь](https://ildar-idrisov.github.io/lfphys/run.html?demo=s26_lamp_circuit&screen=explore&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=s26_lamp_circuit&screen=lab&lang=ru)<br>Сценариев в плеере: 6<br>Та же тема на других уровнях: [s24 · Закон Ома и сопротивление проволоки](visualizations/s24_ohms_law/README.ru.md) (Школа); [s25 · Последовательное, параллельное и смешанное соединения](visualizations/s25_connections/README.ru.md) (Школа); [s27 · ЭДС и внутреннее сопротивление элемента](visualizations/s27_emf_internal_resistance/README.ru.md) (Школа); S28 · Ток в различных средах: металлы, полупроводниковый диод, электролит (Школа, в планах); [s46 · Колебательный контур, резонанс и трансформатор](visualizations/s46_oscillating_circuit/README.ru.md) (Школа); [s32 · Переменный ток, диод и конденсатор](visualizations/s32_ac_filter/README.ru.md) (Школа); [u45 · Трансформатор, инвертор и мягкая коммутация](visualizations/u45_power_electronics/README.ru.md) (Университет); [u46 · Электроны в проводе: I = nqvA](visualizations/u46_electrons_in_wire/README.ru.md) (Университет); [r14 · Цепь в световую секунду: откуда лампа получает энергию](visualizations/r14_long_circuit/README.ru.md) (Исследования) |
| <a href="docs/images/s27_emf_internal_resistance.jpg"><img src="docs/images/s27_emf_internal_resistance.jpg" width="300" alt="s27: ЭДС и внутреннее сопротивление элемента"></a> | **[s27 · ЭДС и внутреннее сопротивление элемента](visualizations/s27_emf_internal_resistance/README.ru.md)**<br>Напряжение элемента падает, когда он работает: часть сразу, часть за секунды.<br>▷ Смотреть на сайте: [Новый элемент на 1 Ом, ключ размыкается через 20 с](https://ildar-idrisov.github.io/lfphys/run.html?rec=s27_emf_internal_resistance/story&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s27_emf_internal_resistance&screen=watch&lang=ru) · [Полная цепь](https://ildar-idrisov.github.io/lfphys/run.html?demo=s27_emf_internal_resistance&screen=explore&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=s27_emf_internal_resistance&screen=lab&lang=ru)<br>Сценариев в плеере: 6<br>Та же тема на других уровнях: [s24 · Закон Ома и сопротивление проволоки](visualizations/s24_ohms_law/README.ru.md) (Школа); [s25 · Последовательное, параллельное и смешанное соединения](visualizations/s25_connections/README.ru.md) (Школа); [s46 · Колебательный контур, резонанс и трансформатор](visualizations/s46_oscillating_circuit/README.ru.md) (Школа); [s26 · Лампа в цепи](visualizations/s26_lamp_circuit/README.ru.md) (Школа); [u46 · Электроны в проводе: I = nqvA](visualizations/u46_electrons_in_wire/README.ru.md) (Университет); [r14 · Цепь в световую секунду: откуда лампа получает энергию](visualizations/r14_long_circuit/README.ru.md) (Исследования); [s30 · Сила Ампера, электродвигатель, сила Лоренца](visualizations/s30_ampere_force/README.ru.md) (Школа) |
| <a href="docs/images/s29_magnetic_field.jpg"><img src="docs/images/s29_magnetic_field.jpg" width="300" alt="s29: Магнитное поле магнитов и токов: опыт Эрстеда, электромагнит"></a> | **[s29 · Магнитное поле магнитов и токов: опыт Эрстеда, электромагнит](visualizations/s29_magnetic_field/README.ru.md)**<br>Включите ток над компасом — и стрелка уйдёт в сторону. А дальше опилки, магниты и электромагнит, который не хочет отпускать.<br>▷ Смотреть на сайте: [Стрелка Эрстеда](https://ildar-idrisov.github.io/lfphys/run.html?rec=s29_magnetic_field/oersted&lang=ru) · [Электромагнит отпускает](https://ildar-idrisov.github.io/lfphys/run.html?rec=s29_magnetic_field/lets_go&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s29_magnetic_field&screen=watch&lang=ru) · [Провод и стрелка](https://ildar-idrisov.github.io/lfphys/run.html?demo=s29_magnetic_field&screen=needle&lang=ru) · [Картины поля](https://ildar-idrisov.github.io/lfphys/run.html?demo=s29_magnetic_field&screen=card&lang=ru) · [Магниты](https://ildar-idrisov.github.io/lfphys/run.html?demo=s29_magnetic_field&screen=magnets&lang=ru) · [Катушка](https://ildar-idrisov.github.io/lfphys/run.html?demo=s29_magnetic_field&screen=coil&lang=ru) · [Электромагнит](https://ildar-idrisov.github.io/lfphys/run.html?demo=s29_magnetic_field&screen=core&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=s29_magnetic_field&screen=lab&lang=ru)<br>Сценариев в плеере: 11<br>Та же тема на других уровнях: [s31 · Электромагнитная индукция: опыты Фарадея, правило Ленца, генератор](visualizations/s31_induction/README.ru.md) (Школа); [s30 · Сила Ампера, электродвигатель, сила Лоренца](visualizations/s30_ampere_force/README.ru.md) (Школа); [s46 · Колебательный контур, резонанс и трансформатор](visualizations/s46_oscillating_circuit/README.ru.md) (Школа) |
| <a href="docs/images/s30_ampere_force.jpg"><img src="docs/images/s30_ampere_force.jpg" width="300" alt="s30: Сила Ампера, электродвигатель, сила Лоренца"></a> | **[s30 · Сила Ампера, электродвигатель, сила Лоренца](visualizations/s30_ampere_force/README.ru.md)**<br>Пустите ток по проводу между магнитами: провод выталкивает вверх, а весы показывают, что магниты прижимает вниз. Затем сделайте из этого двигатель.<br>▷ Смотреть на сайте: [Провод отклоняется](https://ildar-idrisov.github.io/lfphys/run.html?rec=s30_ampere_force/swing&lang=ru) · [Модель двигателя трогается](https://ildar-idrisov.github.io/lfphys/run.html?rec=s30_ampere_force/start&lang=ru) · [Ток катушек увеличивают](https://ildar-idrisov.github.io/lfphys/run.html?rec=s30_ampere_force/sweep&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s30_ampere_force&screen=watch&lang=ru) · [Сила Ампера](https://ildar-idrisov.github.io/lfphys/run.html?demo=s30_ampere_force&screen=force&lang=ru) · [Рамка в поле](https://ildar-idrisov.github.io/lfphys/run.html?demo=s30_ampere_force&screen=coil&lang=ru) · [Подъёмник](https://ildar-idrisov.github.io/lfphys/run.html?demo=s30_ampere_force&screen=hoist&lang=ru) · [Электроны](https://ildar-idrisov.github.io/lfphys/run.html?demo=s30_ampere_force&screen=beam&lang=ru) · [Два провода](https://ildar-idrisov.github.io/lfphys/run.html?demo=s30_ampere_force&screen=wires&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=s30_ampere_force&screen=lab&lang=ru)<br>Сценариев в плеере: 13<br>Та же тема на других уровнях: [s31 · Электромагнитная индукция: опыты Фарадея, правило Ленца, генератор](visualizations/s31_induction/README.ru.md) (Школа); [s29 · Магнитное поле магнитов и токов: опыт Эрстеда, электромагнит](visualizations/s29_magnetic_field/README.ru.md) (Школа); [s27 · ЭДС и внутреннее сопротивление элемента](visualizations/s27_emf_internal_resistance/README.ru.md) (Школа); [s04 · Движение по окружности: конический маятник](visualizations/s04_circular_motion/README.ru.md) (Школа) |
| <a href="docs/images/s31_induction.jpg"><img src="docs/images/s31_induction.jpg" width="300" alt="s31: Электромагнитная индукция: опыты Фарадея, правило Ленца, генератор"></a> | **[s31 · Электромагнитная индукция: опыты Фарадея, правило Ленца, генератор](visualizations/s31_induction/README.ru.md)**<br>Магнит падает сквозь метр медной трубки девятнадцать секунд.<br>▷ Смотреть на сайте: [Магнит вдвигают в LD 562 15 и выдвигают со скоростью 0,3 м/с](https://ildar-idrisov.github.io/lfphys/run.html?rec=s31_induction/faraday&lang=ru) · [Медленное падение: медная и акриловая трубки рядом](https://ildar-idrisov.github.io/lfphys/run.html?rec=s31_induction/slow_fall&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s31_induction&screen=watch&lang=ru) · [Магнит и катушка](https://ildar-idrisov.github.io/lfphys/run.html?demo=s31_induction&screen=coil&lang=ru) · [Кольца Ленца](https://ildar-idrisov.github.io/lfphys/run.html?demo=s31_induction&screen=rings&lang=ru) · [Трубка](https://ildar-idrisov.github.io/lfphys/run.html?demo=s31_induction&screen=pipe&lang=ru) · [Генератор](https://ildar-idrisov.github.io/lfphys/run.html?demo=s31_induction&screen=generator&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=s31_induction&screen=lab&lang=ru)<br>Сценариев в плеере: 9<br>Та же тема на других уровнях: [s46 · Колебательный контур, резонанс и трансформатор](visualizations/s46_oscillating_circuit/README.ru.md) (Школа); [s12 · Маятник и пружина: затухание, вынужденные колебания, резонанс](visualizations/s12_oscillations/README.ru.md) (Школа); [s29 · Магнитное поле магнитов и токов: опыт Эрстеда, электромагнит](visualizations/s29_magnetic_field/README.ru.md) (Школа); [s30 · Сила Ампера, электродвигатель, сила Лоренца](visualizations/s30_ampere_force/README.ru.md) (Школа) |
| <a href="docs/images/s32_ac_filter.jpg"><img src="docs/images/s32_ac_filter.jpg" width="300" alt="s32: Переменный ток, диод и конденсатор"></a> | **[s32 · Переменный ток, диод и конденсатор](visualizations/s32_ac_filter/README.ru.md)**<br>Диод пропускает ток в одну сторону, конденсатор заполняет провалы.<br>▷ Смотреть на сайте: [Лампа на переменном токе](https://ildar-idrisov.github.io/lfphys/run.html?rec=s32_ac_filter/lamp_ac&lang=ru) · [Лампа через диод](https://ildar-idrisov.github.io/lfphys/run.html?rec=s32_ac_filter/half_wave&lang=ru) · [Лампа через мост и конденсатор](https://ildar-idrisov.github.io/lfphys/run.html?rec=s32_ac_filter/smoothed&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s32_ac_filter&screen=watch&lang=ru) · [Фильтр](https://ildar-idrisov.github.io/lfphys/run.html?demo=s32_ac_filter&screen=explore&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=s32_ac_filter&screen=lab&lang=ru)<br>Сценариев в плеере: 6<br>Та же тема на других уровнях: S28 · Ток в различных средах: металлы, полупроводниковый диод, электролит (Школа, в планах); [s46 · Колебательный контур, резонанс и трансформатор](visualizations/s46_oscillating_circuit/README.ru.md) (Школа); U12 · Цепи: переходные процессы в RLC, векторные диаграммы, резонанс, фильтры, длинная линия (Университет, в планах); [s26 · Лампа в цепи](visualizations/s26_lamp_circuit/README.ru.md) (Школа); [u45 · Трансформатор, инвертор и мягкая коммутация](visualizations/u45_power_electronics/README.ru.md) (Университет); [u46 · Электроны в проводе: I = nqvA](visualizations/u46_electrons_in_wire/README.ru.md) (Университет) |
| <a href="docs/images/s46_oscillating_circuit.jpg"><img src="docs/images/s46_oscillating_circuit.jpg" width="300" alt="s46: Колебательный контур, резонанс и трансформатор"></a> | **[s46 · Колебательный контур, резонанс и трансформатор](visualizations/s46_oscillating_circuit/README.ru.md)**<br>Энергия колеблется между конденсатором и катушкой; железо меняет колебания.<br>▷ Смотреть на сайте: [Конденсатор разряжается на катушку без сердечника](https://ildar-idrisov.github.io/lfphys/run.html?rec=s46_oscillating_circuit/free&lang=ru) · [Та же катушка на замкнутом U-образном сердечнике](https://ildar-idrisov.github.io/lfphys/run.html?rec=s46_oscillating_circuit/iron&lang=ru) · [Трансформатор, вторичная обмотка разомкнута](https://ildar-idrisov.github.io/lfphys/run.html?rec=s46_oscillating_circuit/transformer&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s46_oscillating_circuit&screen=watch&lang=ru) · [Свободные колебания](https://ildar-idrisov.github.io/lfphys/run.html?demo=s46_oscillating_circuit&screen=explore&lang=ru) · [Резонанс](https://ildar-idrisov.github.io/lfphys/run.html?demo=s46_oscillating_circuit&screen=resonance&lang=ru) · [Трансформатор](https://ildar-idrisov.github.io/lfphys/run.html?demo=s46_oscillating_circuit&screen=transformer&lang=ru) · [ЛЭП](https://ildar-idrisov.github.io/lfphys/run.html?demo=s46_oscillating_circuit&screen=line&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=s46_oscillating_circuit&screen=lab&lang=ru)<br>Сценариев в плеере: 11<br>Та же тема на других уровнях: [s24 · Закон Ома и сопротивление проволоки](visualizations/s24_ohms_law/README.ru.md) (Школа); [s25 · Последовательное, параллельное и смешанное соединения](visualizations/s25_connections/README.ru.md) (Школа); [s27 · ЭДС и внутреннее сопротивление элемента](visualizations/s27_emf_internal_resistance/README.ru.md) (Школа); [s32 · Переменный ток, диод и конденсатор](visualizations/s32_ac_filter/README.ru.md) (Школа); [s26 · Лампа в цепи](visualizations/s26_lamp_circuit/README.ru.md) (Школа); [u45 · Трансформатор, инвертор и мягкая коммутация](visualizations/u45_power_electronics/README.ru.md) (Университет); [u46 · Электроны в проводе: I = nqvA](visualizations/u46_electrons_in_wire/README.ru.md) (Университет); [s31 · Электромагнитная индукция: опыты Фарадея, правило Ленца, генератор](visualizations/s31_induction/README.ru.md) (Школа); [s29 · Магнитное поле магнитов и токов: опыт Эрстеда, электромагнит](visualizations/s29_magnetic_field/README.ru.md) (Школа) |

**Оптика** · 5

| | |
|---|---|
| <a href="docs/images/s34_mirrors.jpg"><img src="docs/images/s34_mirrors.jpg" width="300" alt="s34: Зеркала: закон отражения, плоские и сферические зеркала"></a> | **[s34 · Зеркала: закон отражения, плоские и сферические зеркала](visualizations/s34_mirrors/README.ru.md)**<br>Луч на зеркале, свеча в стеклянной пластине и картинка перед вогнутым зеркалом: отражённый свет рассчитан — его угол, его яркость и его изображения.<br>▷ Смотреть на сайте: [Вспышка на зеркале с задним серебрением](https://ildar-idrisov.github.io/lfphys/run.html?rec=s34_mirrors/flash&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s34_mirrors&screen=watch&lang=ru) · [Закон отражения](https://ildar-idrisov.github.io/lfphys/run.html?demo=s34_mirrors&screen=disc&lang=ru) · [Плоское зеркало](https://ildar-idrisov.github.io/lfphys/run.html?demo=s34_mirrors&screen=plane&lang=ru) · [Вогнутое и выпуклое](https://ildar-idrisov.github.io/lfphys/run.html?demo=s34_mirrors&screen=curved&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=s34_mirrors&screen=lab&lang=ru)<br>Сценариев в плеере: 6<br>Та же тема на других уровнях: [s37 · Дисперсия: призма, спектр, цвет и радуга](visualizations/s37_dispersion/README.ru.md) (Школа); [s38 · Интерференция, дифракция и поляризация света](visualizations/s38_wave_optics/README.ru.md) (Школа); [s36 · Линзы: изображение на экране и в глазу](visualizations/s36_lenses/README.ru.md) (Школа); [s35 · Преломление света, полное внутреннее отражение, световод](visualizations/s35_refraction/README.ru.md) (Школа) |
| <a href="docs/images/s35_refraction.jpg"><img src="docs/images/s35_refraction.jpg" width="300" alt="s35: Преломление света, полное внутреннее отражение, световод"></a> | **[s35 · Преломление света, полное внутреннее отражение, световод](visualizations/s35_refraction/README.ru.md)**<br>Поворачивайте брусок стекла в луче света: преломлённый луч отклоняется, слабеет и при предельном угле исчезает. А потом проведите свет по изгибам световода.<br>▷ Смотреть на сайте: [Диск поворачивается](https://ildar-idrisov.github.io/lfphys/run.html?rec=s35_refraction/turning&lang=ru) · [Вспышка в S-образном стержне](https://ildar-idrisov.github.io/lfphys/run.html?rec=s35_refraction/flash&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s35_refraction&screen=watch&lang=ru) · [На диске](https://ildar-idrisov.github.io/lfphys/run.html?demo=s35_refraction&screen=disc&lang=ru) · [Призма](https://ildar-idrisov.github.io/lfphys/run.html?demo=s35_refraction&screen=faces&lang=ru) · [Под водой](https://ildar-idrisov.github.io/lfphys/run.html?demo=s35_refraction&screen=water&lang=ru) · [Световод](https://ildar-idrisov.github.io/lfphys/run.html?demo=s35_refraction&screen=guide&lang=ru) · [Изгиб](https://ildar-idrisov.github.io/lfphys/run.html?demo=s35_refraction&screen=bend&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=s35_refraction&screen=lab&lang=ru)<br>Сценариев в плеере: 13<br>Та же тема на других уровнях: [u35 · Оптическая скамья: границы, покрытия, поляризация](visualizations/u35_optics_bench/README.ru.md) (Университет); [s34 · Зеркала: закон отражения, плоские и сферические зеркала](visualizations/s34_mirrors/README.ru.md) (Школа); [s37 · Дисперсия: призма, спектр, цвет и радуга](visualizations/s37_dispersion/README.ru.md) (Школа); [s36 · Линзы: изображение на экране и в глазу](visualizations/s36_lenses/README.ru.md) (Школа); [u31 · Свет на больших расстояниях](visualizations/u31_light_travel/README.ru.md) (Университет) |
| <a href="docs/images/s36_lenses.jpg"><img src="docs/images/s36_lenses.jpg" width="300" alt="s36: Линзы: изображение на экране и в глазу"></a> | **[s36 · Линзы: изображение на экране и в глазу](visualizations/s36_lenses/README.ru.md)**<br>Картинка, линза и экран: двигайте экран и смотрите, как изображение возникает, переворачивается и размывается.<br>▷ Смотреть на сайте: [Вспышка сквозь линзу](https://ildar-idrisov.github.io/lfphys/run.html?rec=s36_lenses/flash&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s36_lenses&screen=watch&lang=ru) · [Линза и экран](https://ildar-idrisov.github.io/lfphys/run.html?demo=s36_lenses&screen=explore&lang=ru) · [Глаз](https://ildar-idrisov.github.io/lfphys/run.html?demo=s36_lenses&screen=eye&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=s36_lenses&screen=lab&lang=ru)<br>Сценариев в плеере: 5<br>Та же тема на других уровнях: [u35 · Оптическая скамья: границы, покрытия, поляризация](visualizations/u35_optics_bench/README.ru.md) (Университет); [s35 · Преломление света, полное внутреннее отражение, световод](visualizations/s35_refraction/README.ru.md) (Школа); [s37 · Дисперсия: призма, спектр, цвет и радуга](visualizations/s37_dispersion/README.ru.md) (Школа); [s34 · Зеркала: закон отражения, плоские и сферические зеркала](visualizations/s34_mirrors/README.ru.md) (Школа); p05 · Оптика и волны (Лаборатории, в планах) |
| <a href="docs/images/s37_dispersion.jpg"><img src="docs/images/s37_dispersion.jpg" width="300" alt="s37: Дисперсия: призма, спектр, цвет и радуга"></a> | **[s37 · Дисперсия: призма, спектр, цвет и радуга](visualizations/s37_dispersion/README.ru.md)**<br>Белый свет через призму: цвета на экране, каждый отклонён на свой угол.<br>▷ Смотреть на сайте: [Опыт Ньютона: вспышка через призму из флинта](https://ildar-idrisov.github.io/lfphys/run.html?rec=s37_dispersion/newton&lang=ru) · [Две призмы: цвета снова сведены вместе](https://ildar-idrisov.github.io/lfphys/run.html?rec=s37_dispersion/recombine&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s37_dispersion&screen=watch&lang=ru) · [Призма](https://ildar-idrisov.github.io/lfphys/run.html?demo=s37_dispersion&screen=prism&lang=ru) · [Цвета и фильтры](https://ildar-idrisov.github.io/lfphys/run.html?demo=s37_dispersion&screen=colours&lang=ru) · [Радуга](https://ildar-idrisov.github.io/lfphys/run.html?demo=s37_dispersion&screen=rainbow&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=s37_dispersion&screen=lab&lang=ru)<br>Сценариев в плеере: 6<br>Та же тема на других уровнях: [s34 · Зеркала: закон отражения, плоские и сферические зеркала](visualizations/s34_mirrors/README.ru.md) (Школа); [s38 · Интерференция, дифракция и поляризация света](visualizations/s38_wave_optics/README.ru.md) (Школа); [s36 · Линзы: изображение на экране и в глазу](visualizations/s36_lenses/README.ru.md) (Школа); [u44 · Рассеяние Ми на капле: радуга и глория](visualizations/u44_mie_scattering/README.ru.md) (Университет); [s35 · Преломление света, полное внутреннее отражение, световод](visualizations/s35_refraction/README.ru.md) (Школа) |
| <a href="docs/images/s38_wave_optics.jpg"><img src="docs/images/s38_wave_optics.jpg" width="300" alt="s38: Интерференция, дифракция и поляризация света"></a> | **[s38 · Интерференция, дифракция и поляризация света](visualizations/s38_wave_optics/README.ru.md)**<br>Через две скрещённые поляризационные плёнки свет почти не проходит; третья плёнка между ними возвращает свет.<br>▷ Смотреть на сайте: [Анализатор вращается за поляризатором; затем третья плёнка](https://ildar-idrisov.github.io/lfphys/run.html?rec=s38_wave_optics/turning&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=s38_wave_optics&screen=watch&lang=ru) · [Щели](https://ildar-idrisov.github.io/lfphys/run.html?demo=s38_wave_optics&screen=slits&lang=ru) · [Решётки](https://ildar-idrisov.github.io/lfphys/run.html?demo=s38_wave_optics&screen=gratings&lang=ru) · [Мыльная плёнка](https://ildar-idrisov.github.io/lfphys/run.html?demo=s38_wave_optics&screen=film&lang=ru) · [Поляризаторы](https://ildar-idrisov.github.io/lfphys/run.html?demo=s38_wave_optics&screen=polar&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=s38_wave_optics&screen=lab&lang=ru)<br>Сценариев в плеере: 7<br>Та же тема на других уровнях: [s34 · Зеркала: закон отражения, плоские и сферические зеркала](visualizations/s34_mirrors/README.ru.md) (Школа); [s37 · Дисперсия: призма, спектр, цвет и радуга](visualizations/s37_dispersion/README.ru.md) (Школа); [u32 · Двухщелевой опыт](visualizations/u32_double_slit/README.ru.md) (Университет); [u38 · Волна в 3D: дифракция на отверстии](visualizations/u38_wave_3d/README.ru.md) (Университет); [r12 · Двухщелевой опыт (длинные щели, 3D): точное уравнение Шрёдингера и траектории Бома](visualizations/r12_double_slit_2d/README.ru.md) (Исследования) |

*Запланированные демонстрации по разделам:*

**Механика** · 7

* S01 · Прямолинейное движение: равномерное и равноускоренное (7, 9, 10 кл.) · *следующая в плане*
* S02 · Свободное падение и опыты Галилея (9, 10 кл.) · *следующая в плане*
* S05 · Законы Ньютона (9, 10 кл.)
* S06 · Сила упругости, закон Гука, вес и невесомость (7, 9, 10 кл.)
* S07 · Сила трения; брусок на наклонной плоскости (7, 9, 10 кл.)
* S09 · Работа, кинетическая и потенциальная энергия, закон сохранения (7, 9, 10 кл.) · *следующая в плане*
* S10 · Импульс, столкновения, реактивное движение (9, 10 кл.)

**Жидкости и газы** · 2

* S15 · Давление в жидкости и газе: закон Паскаля, сообщающиеся сосуды, гидравлический пресс, атмосферное давление (7 кл.)
* S16 · Закон Архимеда; плавание тел (7 кл.)

**Колебания и волны** · 2

* S13 · Механические волны: шнур и волновая ванна (9, 11 кл.)
* S14 · Звук: высота, громкость, резонанс, эффект Доплера (9, 11 кл.)

**Тепловые явления и молекулярная физика** · 5

* S17 · Броуновское движение и диффузия (7, 8, 10 кл.)
* S18 · Теплопередача, количество теплоты, уравнение теплового баланса (8, 10 кл.)
* S19 · Плавление, кипение, испарение, влажность (8, 10 кл.)
* S20 · Газовые законы: изотерма, изобара, изохора (8, 10 кл.)
* S21 · Первый закон термодинамики и тепловые машины (8, 10 кл.)

**Электричество и магнетизм** · 4

* S22 · Электрические заряды и поле (8, 10 кл.)
* S23 · Конденсатор (10 кл.)
* S28 · Ток в различных средах: металлы, полупроводниковый диод, электролит (8, 10 кл.). Уже есть на другом уровне: [s26 · Лампа в цепи](visualizations/s26_lamp_circuit/README.ru.md) (Школа); [s32 · Переменный ток, диод и конденсатор](visualizations/s32_ac_filter/README.ru.md) (Школа); [u46 · Электроны в проводе: I = nqvA](visualizations/u46_electrons_in_wire/README.ru.md) (Университет); [r14 · Цепь в световую секунду: откуда лампа получает энергию](visualizations/r14_long_circuit/README.ru.md) (Исследования)
* S33 · Электромагнитные волны: излучение, отражение, поляризация, шкала волн (9, 11 кл.)

**Теория относительности** · 1

* S39 · Основы СТО: относительность одновременности, замедление времени, сокращение длины, E = mc² (11 кл.). Уже есть на другом уровне: [u31 · Свет на больших расстояниях](visualizations/u31_light_travel/README.ru.md) (Университет); [u39 · Что видит быстрый наблюдатель](visualizations/u39_fast_observer/README.ru.md) (Университет)

**Квантовая физика** · 1

* S40 · Фотоэффект: опыты Столетова, законы, уравнение Эйнштейна (11 кл.)

**Атомная физика** · 2

* S41 · Опыт Резерфорда и модель атома (9, 11 кл.)
* S42 · Линейчатые спектры, уровни энергии, постулаты Бора (9, 11 кл.). Уже есть на другом уровне: [u40 · Атом водорода в 3D: орбитали](visualizations/u40_hydrogen_3d/README.ru.md) (Университет)

**Ядерная физика** · 2

* S43 · Радиоактивность: α, β, γ, период полураспада, фон (9, 11 кл.)
* S44 · Ядерные реакции, энергия связи, деление и синтез (9, 11 кл.)

**Астрофизика и космология** · 1

* S45 · Расширение Вселенной: закон Хаббла (11 кл.)

### Университет

Опыты университетских курсов, рассчитанные из законов.

**Электричество и магнетизм** · 2

| | |
|---|---|
| <a href="docs/images/u45_power_electronics.jpg"><img src="docs/images/u45_power_electronics.jpg" width="300" alt="u45: Трансформатор, инвертор и мягкая коммутация"></a> | **[u45 · Трансформатор, инвертор и мягкая коммутация](visualizations/u45_power_electronics/README.ru.md)**<br>По критерию самой платы — без плато Миллера — опережающая стойка переключается мягко начиная с 89 % полной нагрузки, как измерено в AN201709; отстающая — здесь с 40 %, на плате — примерно с четверти.<br>*Курсы:* R. W. Erickson, D. Maksimović, Fundamentals of Power Electronics, 2-е изд. (2001), гл. магнитные компоненты, инверторы, резонансное преобразование и мягкая коммутация; Infineon AN201709, 800 W ZVS phase shift full bridge evaluation board, ред. 1.1 (2025), гл. 2.1, 3.3, 4.1–4.4, 5.1<br>▷ Смотреть на сайте: [Преобразователь AN201709 при полной нагрузке](https://ildar-idrisov.github.io/lfphys/run.html?rec=u45_power_electronics/converter&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=u45_power_electronics&screen=watch&lang=ru) · [Трансформатор](https://ildar-idrisov.github.io/lfphys/run.html?demo=u45_power_electronics&screen=transformer&lang=ru) · [Инвертор](https://ildar-idrisov.github.io/lfphys/run.html?demo=u45_power_electronics&screen=inverter&lang=ru) · [Мягкая коммутация](https://ildar-idrisov.github.io/lfphys/run.html?demo=u45_power_electronics&screen=soft&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=u45_power_electronics&screen=lab&lang=ru)<br>Сценариев в плеере: 4<br>Та же тема на других уровнях: U12 · Цепи: переходные процессы в RLC, векторные диаграммы, резонанс, фильтры, длинная линия (Университет, в планах); [s26 · Лампа в цепи](visualizations/s26_lamp_circuit/README.ru.md) (Школа); [s32 · Переменный ток, диод и конденсатор](visualizations/s32_ac_filter/README.ru.md) (Школа); [u46 · Электроны в проводе: I = nqvA](visualizations/u46_electrons_in_wire/README.ru.md) (Университет); [s46 · Колебательный контур, резонанс и трансформатор](visualizations/s46_oscillating_circuit/README.ru.md) (Школа) |
| <a href="docs/images/u46_electrons_in_wire.jpg"><img src="docs/images/u46_electrons_in_wire.jpg" width="300" alt="u46: Электроны в проводе: I = nqvA"></a> | **[u46 · Электроны в проводе: I = nqvA](visualizations/u46_electrons_in_wire/README.ru.md)**<br>74 мкм в секунду вдоль провода и 20 см в случайную сторону: ток — это среднее по 10¹⁰<br>*Курсы:* Н. Ашкрофт, Н. Мермин, Физика твёрдого тела (1976; рус. пер. 1979), гл. 1–2; Э. Парселл, Д. Морин, Электричество и магнетизм, 3-е изд. (2013), гл. 4<br>▷ Смотреть на сайте: [10⁸ меченых электронов, 1 А в 1 мм²](https://ildar-idrisov.github.io/lfphys/run.html?rec=u46_electrons_in_wire/story&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=u46_electrons_in_wire&screen=watch&lang=ru) · [Дрейф и диффузия](https://ildar-idrisov.github.io/lfphys/run.html?demo=u46_electrons_in_wire&screen=explore&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=u46_electrons_in_wire&screen=lab&lang=ru)<br>Сценариев в плеере: 3<br>Та же тема на других уровнях: [s24 · Закон Ома и сопротивление проволоки](visualizations/s24_ohms_law/README.ru.md) (Школа); [s25 · Последовательное, параллельное и смешанное соединения](visualizations/s25_connections/README.ru.md) (Школа); [s27 · ЭДС и внутреннее сопротивление элемента](visualizations/s27_emf_internal_resistance/README.ru.md) (Школа); S28 · Ток в различных средах: металлы, полупроводниковый диод, электролит (Школа, в планах); [s46 · Колебательный контур, резонанс и трансформатор](visualizations/s46_oscillating_circuit/README.ru.md) (Школа); U12 · Цепи: переходные процессы в RLC, векторные диаграммы, резонанс, фильтры, длинная линия (Университет, в планах); p06 · Электричество и магнетизм (Лаборатории, в планах); [s26 · Лампа в цепи](visualizations/s26_lamp_circuit/README.ru.md) (Школа); [s32 · Переменный ток, диод и конденсатор](visualizations/s32_ac_filter/README.ru.md) (Школа); [u45 · Трансформатор, инвертор и мягкая коммутация](visualizations/u45_power_electronics/README.ru.md) (Университет); [r14 · Цепь в световую секунду: откуда лампа получает энергию](visualizations/r14_long_circuit/README.ru.md) (Исследования) |

**Оптика** · 4

| | |
|---|---|
| <a href="docs/images/u35_optics_bench.jpg"><img src="docs/images/u35_optics_bench.jpg" width="300" alt="u35: Оптическая скамья: границы, покрытия, поляризация"></a> | **[u35 · Оптическая скамья: границы, покрытия, поляризация](visualizations/u35_optics_bench/README.ru.md)**<br>Фотоны по одному падают на границу и делятся в тех долях, которые дают уравнения Максвелла.<br>*Курсы:* Хехт. Оптика, гл. 4, 8, 9; Сивухин. Общий курс физики, т. IV: Оптика, гл. V<br>▷ Смотреть на сайте: [По одному фотону на стекло N-BK7: сюжет наблюдения](https://ildar-idrisov.github.io/lfphys/run.html?rec=u35_optics_bench/story&lang=ru) · [Полное внутреннее отражение: N-BK7 → воздух под углом 60°, за критическим углом](https://ildar-idrisov.github.io/lfphys/run.html?rec=u35_optics_bench/tir&lang=ru) · [Стекло N-BK7 под углом Брюстера из воздуха (неполяризованный свет: отражается только s)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u35_optics_bench/brewster&lang=ru) · [Поверхностный плазмонный резонанс (Кречман): призма N-BK7, 50 нм золота, воздух, свет p](https://ildar-idrisov.github.io/lfphys/run.html?rec=u35_optics_bench/spr&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=u35_optics_bench&screen=watch&lang=ru) · [Граница](https://ildar-idrisov.github.io/lfphys/run.html?demo=u35_optics_bench&screen=explore&lang=ru) · [Покрытия](https://ildar-idrisov.github.io/lfphys/run.html?demo=u35_optics_bench&screen=coatings&lang=ru) · [Поляризация](https://ildar-idrisov.github.io/lfphys/run.html?demo=u35_optics_bench&screen=polarisation&lang=ru) · [Сдвиги пучка](https://ildar-idrisov.github.io/lfphys/run.html?demo=u35_optics_bench&screen=beams&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=u35_optics_bench&screen=lab&lang=ru)<br>Сценариев в плеере: 19<br>Та же тема на других уровнях: [s35 · Преломление света, полное внутреннее отражение, световод](visualizations/s35_refraction/README.ru.md) (Школа); [s36 · Линзы: изображение на экране и в глазу](visualizations/s36_lenses/README.ru.md) (Школа) |
| <a href="docs/images/u38_wave_3d.jpg"><img src="docs/images/u38_wave_3d.jpg" width="300" alt="u38: Волна в 3D: дифракция на отверстии"></a> | **[u38 · Волна в 3D: дифракция на отверстии](visualizations/u38_wave_3d/README.ru.md)**<br>Свет проходит через две щели конечной длины: поле за ними в 3D, срезы под любым углом, поток энергии.<br>*Курсы:* Холлидей, Резник, Уокер. Основы физики, гл. 36; Хехт. Оптика, гл. 10<br>▷ Смотреть на сайте: [Две щели конечной длины: весь объём](https://ildar-idrisov.github.io/lfphys/run.html?rec=u38_wave_3d/double&lang=ru)<br>Сценариев в плеере: 5<br>Та же тема на других уровнях: [s38 · Интерференция, дифракция и поляризация света](visualizations/s38_wave_optics/README.ru.md) (Школа) |
| <a href="docs/images/u43_optical_vortices.jpg"><img src="docs/images/u43_optical_vortices.jpg" width="300" alt="u43: Оптические вихри: пучки Лагерра–Гаусса, орбитальный момент импульса, вращательный эффект Доплера"></a> | **[u43 · Оптические вихри: пучки Лагерра–Гаусса, орбитальный момент импульса, вращательный эффект Доплера](visualizations/u43_optical_vortices/README.ru.md)**<br>Свет со спиральными фронтами: закрученный поток энергии, угловой момент на фотон и биения от вращающегося диска.<br>*Курсы:* Аллен, Бейерсберген, Спреу, Вурдман, Phys. Rev. A 45, 8185 (1992); Хехт. Оптика<br>▷ Смотреть на сайте: [LG₀³, σ = +1: три винтовых фронта, точная модель, вращающийся диск](https://ildar-idrisov.github.io/lfphys/run.html?rec=u43_optical_vortices/lg3&lang=ru) · [Острая фокусировка: l = 1, σ = −1, w0 = 0,6 λ — продольное поле и спин-орбитальное расщепление](https://ildar-idrisov.github.io/lfphys/run.html?rec=u43_optical_vortices/tight&lang=ru) · [Призма Дове вращается: сдвиг частоты 2\|l\|f у пучка l = 2](https://ildar-idrisov.github.io/lfphys/run.html?rec=u43_optical_vortices/dove&lang=ru)<br>Сценариев в плеере: 9 |
| <a href="docs/images/u44_mie_scattering.jpg"><img src="docs/images/u44_mie_scattering.jpg" width="300" alt="u44: Рассеяние Ми на капле: радуга и глория"></a> | **[u44 · Рассеяние Ми на капле: радуга и глория](visualizations/u44_mie_scattering/README.ru.md)**<br>Солнечный свет на каплях воды: радуга, её дополнительные дуги и глория из точного ряда Ми.<br>*Курсы:* Борен, Хафмен. Поглощение и рассеяние света малыми частицами; Хехт. Оптика<br>▷ Смотреть на сайте: [Радуга: капли радиусом 0,15 мм ± 2 % в солнечном свете — первичная и вторичная дуги, полоса Александра, дополнительные дуги](https://ildar-idrisov.github.io/lfphys/run.html?rec=u44_mie_scattering/rainbow&lang=ru) · [Дополнительные дуги: почти одинаковые капли радиусом 0,1 мм ± 0,5 %](https://ildar-idrisov.github.io/lfphys/run.html?rec=u44_mie_scattering/supernumerary&lang=ru) · [Глория: облачные капли радиусом 8 мкм ± 10 % — цветные кольца у антисолнечной точки](https://ildar-idrisov.github.io/lfphys/run.html?rec=u44_mie_scattering/glory&lang=ru)<br>Сценариев в плеере: 7<br>Та же тема на других уровнях: [s37 · Дисперсия: призма, спектр, цвет и радуга](visualizations/s37_dispersion/README.ru.md) (Школа) |

**Теория относительности** · 3

| | |
|---|---|
| <a href="docs/images/u31_light_travel.jpg"><img src="docs/images/u31_light_travel.jpg" width="300" alt="u31: Свет на больших расстояниях"></a> | **[u31 · Свет на больших расстояниях](visualizations/u31_light_travel/README.ru.md)**<br>Свет уходит от Солнца и примерно через 8 минут доходит до Земли; световые конусы, отклонение света, одновременность.<br>*Курсы:* Тейлор, Уилер. Физика пространства-времени; Хартл. Гравитация: введение в общую теорию относительности Эйнштейна; Холлидей, Резник, Уокер. Основы физики, гл. 37; Сивухин. Общий курс физики, т. IV: Оптика, гл. IX<br>▷ Смотреть на сайте: [Солнце → Земля (стандартная физика)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u31_light_travel/sun_earth&lang=ru) · [Измерение c: покой, по ходу света, навстречу (СТО)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u31_light_travel/measure_c&lang=ru) *(модифицированная физика)* · [Чёрная дыра 10 M☉: отклонение, тень, два изображения](https://ildar-idrisov.github.io/lfphys/run.html?rec=u31_light_travel/lensing&lang=ru)<br>Сценариев в плеере: 10<br>Та же тема на других уровнях: S39 · Основы СТО: относительность одновременности, замедление времени, сокращение длины, E = mc² (Школа, в планах); [s35 · Преломление света, полное внутреннее отражение, световод](visualizations/s35_refraction/README.ru.md) (Школа) |
| <a href="docs/images/u34_orbits.jpg"><img src="docs/images/u34_orbits.jpg" width="300" alt="u34: Орбиты и часы: ОТО и Ньютон"></a> | **[u34 · Орбиты и часы: ОТО и Ньютон](visualizations/u34_orbits/README.ru.md)**<br>Орбита у чёрной дыры превращается в розетку, а часы тела идут медленнее часов далёкого наблюдателя.<br>*Курсы:* Хартл. Гравитация: введение в общую теорию относительности Эйнштейна, гл. 9, 10; Тейлор, Уилер, Бертшингер. Исследуя чёрные дыры<br>▷ Смотреть на сайте: [Чёрная дыра 10 M☉: розетка рядом с замкнутым эллипсом Ньютона](https://ildar-idrisov.github.io/lfphys/run.html?rec=u34_orbits/story&lang=ru) · [Чёрная дыра 10 M☉: розетка (перицентр 20M)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u34_orbits/rosette&lang=ru) · [Меркурий у Солнца (слабое поле, 43″ за век)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u34_orbits/mercury&lang=ru) · [Падение внутри последней устойчивой орбиты (5,5M, скорость −0,5 %)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u34_orbits/plunge&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=u34_orbits&screen=watch&lang=ru) · [Исследование](https://ildar-idrisov.github.io/lfphys/run.html?demo=u34_orbits&screen=explore&lang=ru) · [Вращение](https://ildar-idrisov.github.io/lfphys/run.html?demo=u34_orbits&screen=kerr&lang=ru) · [Спираль](https://ildar-idrisov.github.io/lfphys/run.html?demo=u34_orbits&screen=inspiral&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=u34_orbits&screen=lab&lang=ru)<br>Сценариев в плеере: 8<br>Та же тема на других уровнях: [s11 · Тяготение и спутники: пушка Ньютона и первая космическая скорость](visualizations/s11_satellites/README.ru.md) (Школа); [p01 · Космос и гравитация](visualizations/p01_gravity/README.ru.md) (Лаборатории) |
| <a href="docs/images/u39_fast_observer.jpg"><img src="docs/images/u39_fast_observer.jpg" width="300" alt="u39: Что видит быстрый наблюдатель"></a> | **[u39 · Что видит быстрый наблюдатель](visualizations/u39_fast_observer/README.ru.md)**<br>Шар, пролетающий со скоростью 0,9 c, по-прежнему выглядит круглым: куб поворачивается, цвета смещаются, картина сгущается вперёд.<br>*Курсы:* Террелл (1959) и Пенроуз (1959): невидимость лоренцева сокращения; Фейнмановские лекции по физике, т. I, гл. 34<br>▷ Смотреть на сайте: [Пролёт куба и шара при β = 0,9: поворот Террелла, шар остаётся кругом](https://ildar-idrisov.github.io/lfphys/run.html?rec=u39_fast_observer/terrell&lang=ru) · [Полёт по улице при β = 0,9: аберрация, синий цвет впереди, яркость](https://ildar-idrisov.github.io/lfphys/run.html?rec=u39_fast_observer/city&lang=ru)<br>Сценариев в плеере: 7<br>Та же тема на других уровнях: S39 · Основы СТО: относительность одновременности, замедление времени, сокращение длины, E = mc² (Школа, в планах) |

**Квантовая физика** · 3

| | |
|---|---|
| <a href="docs/images/u32_double_slit.jpg"><img src="docs/images/u32_double_slit.jpg" width="300" alt="u32: Двухщелевой опыт"></a> | **[u32 · Двухщелевой опыт](visualizations/u32_double_slit/README.ru.md)**<br>Частицы попадают на экран по одной; полосы набираются попадание за попаданием и исчезают при метке пути.<br>*Курсы:* Фейнмановские лекции по физике, т. III, гл. 1; Гриффитс, Шретер. Введение в квантовую механику; Холлидей, Резник, Уокер. Основы физики, гл. 35, 38; Хехт. Оптика, гл. 9<br>▷ Смотреть на сайте: [Двойная щель шаг за шагом](https://ildar-idrisov.github.io/lfphys/run.html?rec=u32_double_slit/story&lang=ru) · [Фотоны 633 нм, две щели (Юнг, по одному фотону)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u32_double_slit/young&lang=ru) · [Квантовый ластик: метки H/V + анализатор 45°](https://ildar-idrisov.github.io/lfphys/run.html?rec=u32_double_slit/eraser&lang=ru) · [Электроны: эффект Ааронова–Бома (поток ½ h/e)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u32_double_slit/aharonov_bohm&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=u32_double_slit&screen=watch&lang=ru) · [Исследование](https://ildar-idrisov.github.io/lfphys/run.html?demo=u32_double_slit&screen=explore&lang=ru)<br>Сценариев в плеере: 20<br>Та же тема на других уровнях: [s38 · Интерференция, дифракция и поляризация света](visualizations/s38_wave_optics/README.ru.md) (Школа); [r12 · Двухщелевой опыт (длинные щели, 3D): точное уравнение Шрёдингера и траектории Бома](visualizations/r12_double_slit_2d/README.ru.md) (Исследования); [r01 · Когда набирается фаза Ааронова–Бома? Поток, включённый во время полёта](visualizations/r01_ab_switch_2d/README.ru.md) (Исследования); R02 · Отложенная метка пути и её стирание для массивных частиц в пространственной двойной щели (Исследования, в планах); [r03 · Интерференция высших порядков в реальных щелях: κ Соркина для волн материи — стенд для систематического порога](visualizations/r03_sorkin_plate_2d/README.ru.md) (Исследования); R05 · Импульсный скалярный (электрический) эффект Ааронова–Бома: расчёты для проекта эксперимента (Исследования, в планах); R08 · Частичная метка пути и пересечение бомовских траекторий (Исследования, в планах); R09 · Щель, модулированная во времени (Исследования, в планах) |
| <a href="docs/images/u33_quantum_1d.jpg"><img src="docs/images/u33_quantum_1d.jpg" width="300" alt="u33: Квантовая частица в одном измерении"></a> | **[u33 · Квантовая частица в одном измерении](visualizations/u33_quantum_1d/README.ru.md)**<br>Волна электрона встречает барьер: часть проходит сквозь него, а отдельные срабатывания детекторов следуют рассчитанным вероятностям.<br>*Курсы:* Гриффитс, Шретер. Введение в квантовую механику, гл. 2; Холлидей, Резник, Уокер. Основы физики, гл. 39; Янг, Фридман. Университетская физика, гл. 40<br>▷ Смотреть на сайте: [Туннелирование электрона через барьер 1 эВ × 0,6 нм](https://ildar-idrisov.github.io/lfphys/run.html?rec=u33_quantum_1d/tunnel&lang=ru) · [То же глазами Бома: траектории](https://ildar-idrisov.github.io/lfphys/run.html?rec=u33_quantum_1d/bohm&lang=ru)<br>Сценариев в плеере: 9 |
| <a href="docs/images/u37_bell_test.jpg"><img src="docs/images/u37_bell_test.jpg" width="300" alt="u37: Тест Белла: запутанные пары"></a> | **[u37 · Тест Белла: запутанные пары](visualizations/u37_bell_test/README.ru.md)**<br>Запутанные пары приходят на две удалённые станции; параметр CHSH превышает 2 — предел любой локальной теории.<br>*Курсы:* Сакураи, Наполитано. Современная квантовая механика, гл. 3; Гриффитс, Шретер. Введение в квантовую механику, гл. 12; Белл. Говоримое и неговоримое в квантовой механике<br>▷ Смотреть на сайте: [Фотоны \|Φ+⟩, квантовая механика: оптимальные углы CHSH 0°, 45° / 22,5°, 67,5°, случайный выбор](https://ildar-idrisov.github.io/lfphys/run.html?rec=u37_bell_test/story&lang=ru) · [Фотоны \|Φ+⟩, квантовая механика: оптимальные углы CHSH 0°, 45° / 22,5°, 67,5°, случайный выбор](https://ildar-idrisov.github.io/lfphys/run.html?rec=u37_bell_test/chsh&lang=ru) · [Фотоны, локальные скрытые параметры: поляризационная модель (модификация)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u37_bell_test/local_model&lang=ru) *(модифицированная физика)* · [Кривая E(Δ): фотоны, фиксированные настройки a = b = 0° — двигайте b](https://ildar-idrisov.github.io/lfphys/run.html?rec=u37_bell_test/scan&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=u37_bell_test&screen=watch&lang=ru) · [Исследование](https://ildar-idrisov.github.io/lfphys/run.html?demo=u37_bell_test&screen=explore&lang=ru) · [Лабораторная работа](https://ildar-idrisov.github.io/lfphys/run.html?demo=u37_bell_test&screen=lab&lang=ru)<br>Сценариев в плеере: 13 |

**Атомная физика** · 1

| | |
|---|---|
| <a href="docs/images/u40_hydrogen_3d.jpg"><img src="docs/images/u40_hydrogen_3d.jpg" width="300" alt="u40: Атом водорода в 3D: орбитали"></a> | **[u40 · Атом водорода в 3D: орбитали](visualizations/u40_hydrogen_3d/README.ru.md)**<br>Орбитали водорода в 3D: облака, узлы, кольцевые токи и суперпозиция, колеблющаяся с боровской частотой.<br>*Курсы:* Гриффитс, Шретер. Введение в квантовую механику, гл. 4; Янг, Фридман. Университетская физика, гл. 41; Сивухин. Общий курс физики, т. V: Атомная и ядерная физика<br>▷ Смотреть на сайте: [3d_z²: лепестки вдоль z и кольцо](https://ildar-idrisov.github.io/lfphys/run.html?rec=u40_hydrogen_3d/3dz2&lang=ru) · [2p, m = +1, комплексная: бублик и кольцевой ток](https://ildar-idrisov.github.io/lfphys/run.html?rec=u40_hydrogen_3d/ring_current&lang=ru) · [1s + 2p_z: облако качается вдоль z с частотой Бора (суперпозиция)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u40_hydrogen_3d/superposition&lang=ru)<br>Сценариев в плеере: 10<br>Та же тема на других уровнях: S42 · Линейчатые спектры, уровни энергии, постулаты Бора (Школа, в планах) |

**Физика элементарных частиц** · 2

| | |
|---|---|
| <a href="docs/images/u36_qcd.jpg"><img src="docs/images/u36_qcd.jpg" width="300" alt="u36: КХД: асимптотическая свобода и кварконий"></a> | **[u36 · КХД: асимптотическая свобода и кварконий](visualizations/u36_qcd/README.ru.md)**<br>Константа сильного взаимодействия слабеет на малых расстояниях; кварковая модель даёт уровни чармония, близкие к измеренным.<br>*Курсы:* Гриффитс. Введение в физику элементарных частиц; Обзор физики частиц (Particle Data Group)<br>▷ Смотреть на сайте: [Асимптотическая свобода и чармоний (PDG 2024, модель Корнелла)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u36_qcd/charmonium&lang=ru) · [Боттомоний](https://ildar-idrisov.github.io/lfphys/run.html?rec=u36_qcd/bottomonium&lang=ru)<br>Сценариев в плеере: 4 |
| <a href="docs/images/u41_quarkonium_3d.jpg"><img src="docs/images/u41_quarkonium_3d.jpg" width="300" alt="u41: Кварконий в 3D: волновые функции"></a> | **[u41 · Кварконий в 3D: волновые функции](visualizations/u41_quarkonium_3d/README.ru.md)**<br>Чармоний и боттомоний в 3D: облака пары кварков, их узлы и расщепления уровней в сравнении с экспериментом.<br>*Курсы:* Гриффитс. Введение в физику элементарных частиц, гл. 5<br>▷ Смотреть на сайте: [cc̄ 2S (ψ(2S)): один радиальный узел](https://ildar-idrisov.github.io/lfphys/run.html?rec=u41_quarkonium_3d/cc_2s&lang=ru) · [bb̄ 1S (Υ(1S)): облако теснее, кварки тяжелее](https://ildar-idrisov.github.io/lfphys/run.html?rec=u41_quarkonium_3d/bb_1s&lang=ru) · [cc̄ 1S + 1P_z: пара качается с частотой перехода (суперпозиция)](https://ildar-idrisov.github.io/lfphys/run.html?rec=u41_quarkonium_3d/superposition&lang=ru)<br>Сценариев в плеере: 10 |

**Астрофизика и космология** · 1

| | |
|---|---|
| <a href="docs/images/u42_kerr_shadow.jpg"><img src="docs/images/u42_kerr_shadow.jpg" width="300" alt="u42: Тень чёрной дыры Керра и её фотонные кольца"></a> | **[u42 · Тень чёрной дыры Керра и её фотонные кольца](visualizations/u42_kerr_shadow/README.ru.md)**<br>Вращающаяся чёрная дыра с диском газа: тень и фотонные кольца, рассчитанные луч за лучом, в сравнении с EHT.<br>*Курсы:* Хартл. Гравитация: введение в общую теорию относительности Эйнштейна, гл. 15; Чандрасекар. Математическая теория чёрных дыр; Коллаборация Event Horizon Telescope, ApJ Letters 875 (2019)<br>▷ Смотреть на сайте: [M87*: a = 0,9, наклон 163° (как у EHT при a &gt; 0), диск Каннингема — тень, кольцо линзирования, фотонное кольцо](https://ildar-idrisov.github.io/lfphys/run.html?rec=u42_kerr_shadow/m87&lang=ru) · [Диск с ребра (θ = 90°), a = 0,99: тень сплюснута, кольца несимметричны](https://ildar-idrisov.github.io/lfphys/run.html?rec=u42_kerr_shadow/edge_on&lang=ru) · [Что, если: метрика Йоханнсена с α₁₃ = 3 — тень больше, сравнение с EHT](https://ildar-idrisov.github.io/lfphys/run.html?rec=u42_kerr_shadow/whatif&lang=ru) *(модифицированная физика)*<br>Сценариев в плеере: 6<br>Та же тема на других уровнях: R10 · Фотонные кольца вне метрики Керра: эталон для воспроизведения (Исследования, в планах) |

<details>
<summary>в плане 30</summary>

**Механика** · 3

* U01 · Лагранжева механика и хаос: двойной маятник, фазовый портрет, сечения Пуанкаре, показатель Ляпунова
* U02 · Твёрдое тело: уравнения Эйлера, эффект Джанибекова, прецессия и нутация гироскопа
* U03 · Неинерциальные системы отсчёта: маятник Фуко, сила Кориолиса

**Жидкости и газы** · 1

* U30 · Режимы течения: Пуазейль, Бернулли и Вентури, число Рейнольдса от ползущего течения до дорожки Кармана

**Колебания и волны** · 1

* U04 · Связанные осцилляторы, нормальные моды, биения, резонансная кривая и добротность

**Тепловые явления и молекулярная физика** · 3

* U05 · Кинетическая теория из атомов: распределение Максвелла–Больцмана, барометрическая формула, длина свободного пробега, перенос
* U06 · Тепловые машины и энтропия: циклы Карно и Отто из молекулярной динамики, диаграммы P–V и T–S, необратимость
* U08 · Излучение чёрного тела: моды полости, Рэлей–Джинс против Планка, Вин, Стефан–Больцман

**Электричество и магнетизм** · 6

* U09 · Электростатика: краевые задачи, метод изображений, мультиполи, ёмкость, диэлектрики
* U10 · Магнитостатика и индуктивность: закон Био–Савара, катушки Гельмгольца, теорема о циркуляции, взаимная индукция
* U11 · Заряженные частицы в полях: циклотрон, масс-спектрометр, дрейф E×B, магнитная ловушка, эффект Холла
* U12 · Цепи: переходные процессы в RLC, векторные диаграммы, резонанс, фильтры, длинная линия. Уже есть на другом уровне: [s32 · Переменный ток, диод и конденсатор](visualizations/s32_ac_filter/README.ru.md) (Школа); [u45 · Трансформатор, инвертор и мягкая коммутация](visualizations/u45_power_electronics/README.ru.md) (Университет); [u46 · Электроны в проводе: I = nqvA](visualizations/u46_electrons_in_wire/README.ru.md) (Университет); [r14 · Цепь в световую секунду: откуда лампа получает энергию](visualizations/r14_long_circuit/README.ru.md) (Исследования)
* U13 · Излучение зарядов: поле ускоренного заряда (излом силовых линий), диполь, формула Лармора, синхротронное излучение
* U14 · Волны в веществе и волноводах: моды волновода, резонатор, затухающая волна, одномерный фотонный кристалл

**Оптика** · 3

* U15 · Интерферометры и когерентность: Майкельсон, Маха–Цендер, Фабри–Перо, фурье-спектроскопия
* U16 · Фурье-оптика: дифракция Фраунгофера как преобразование Фурье, 4f-фильтрация, разрешение решётки, теория Аббе
* U17 · Поляризация и кристаллооптика: формализмы Джонса и Мюллера, фазовые пластинки, двулучепреломление

**Теория относительности** · 1

* U27 · Диаграммы Минковского и парадокс близнецов. Уже есть на другом уровне: [r11 · Прецессия Томаса–Вигнера в 3D](visualizations/r11_thomas_3d/README.ru.md) (Исследования)

**Квантовая физика** · 2

* U18 · Опыт Штерна–Герлаха и спин: последовательные приборы, прецессия Лармора
* U20 · Фотоны: фотоэффект (h/e по Милликену), эффект Комптона

**Атомная физика** · 3

* U19 · Двухуровневый атом: осцилляции Раби, метод Рамси, сфера Блоха, оптические уравнения Блоха, спонтанное излучение, квантовые скачки
* U22 · Атом: серии водорода, тонкая структура, эффект Зеемана, правила отбора
* U24 · Резерфордовское рассеяние и сечение

**Физика конденсированного состояния** · 3

* U07 · Модель Изинга и фазовые переходы
* U21 · Дифракция электронов на кристалле: опыт Дэвиссона–Джермера, кольца Дебая–Шеррера, закон Брэгга
* U23 · Энергетические зоны: модель Кронига–Пенни, сильная связь, блоховские осцилляции

**Ядерная физика** · 1

* U25 · Ядро: цепочки распадов (Бейтман), α-распад как туннелирование (Гамов), формула Вайцзеккера

**Физика элементарных частиц** · 1

* U26 · Релятивистская кинематика: инвариантная масса, распады, пороги реакций

**Астрофизика и космология** · 2

* U28 · Гравитационные волны от двойной системы: чирп, h₊ и h×, пульсар Халса–Тейлора
* U29 · Космология: история расширения, диаграмма Хаббла, расстояния, возраст, горизонты

</details>

### Исследования

Постановки, которых ещё никто не рассчитывал, — для изучения сложных законов; всякая новизна — гипотеза.

**Электричество и магнетизм** · 1

| | |
|---|---|
| <a href="docs/images/r14_long_circuit.jpg"><img src="docs/images/r14_long_circuit.jpg" width="300" alt="r14: Цепь в световую секунду: откуда лампа получает энергию"></a> | **[r14 · Цепь в световую секунду: откуда лампа получает энергию](visualizations/r14_long_circuit/README.ru.md)**<br>Ток лампы начинается через 3,3 нс после включения, когда поле пересекло зазор, а ток вдоль медных проводов доходит до их дальних концов лишь за минуты.<br>*Вопрос:* Когда, сколько и каким путём получает энергию лампа в цепи длиной в световую секунду с настоящими проводами и настоящей лампой — и как долго связанный с полем (антенный) ток, текущий в проводах помимо линейного, держит лампу ниже предсказания теории линий? · **Статус: гипотеза**<br>*Предшествующие работы:* [Veritasium, «The Big Misconception About Electricity» (video, 2021)](https://www.veritasium.com/videos/2021/11/19/the-big-misconception-about-electricity); [Veritasium, «How Electricity Actually Works» (video, 2022: simulations with Ansys and Richard Abbott's modelling; its numbers are in the video only, none taken)](https://www.veritasium.com/videos/2022/5/5/how-electricity-actually-works); [Lenz, «The Cable to the Moon», arXiv:2501.03896 (2025)](https://arxiv.org/abs/2501.03896); [Pejović, «Transmission Lines and Light Bulbs: A Case Study» (slides, 2022)](https://doi.org/10.5281/zenodo.6087979); [Frei, «How Long Does It Take an Engineer to Turn on a Light Bulb?» (COMSOL blog, 2022)](https://www.comsol.com/blogs/how-long-does-it-take-an-engineer-to-turn-on-a-light-bulb); [Marin, Sensor and Simulation Note 173 (1973): two parallel wires, the modes](https://summa.unm.edu/notes/SSN/note173.pdf); [Latham & Lee, Sensor and Simulation Note 83 (1969): an infinite antenna with uniform resistive loading, its radiated field after a step (the mechanism of the long antenna current, one wire)](https://summa.unm.edu/notes/SSN/note83.pdf); [Marin, Sensor and Simulation Note 101 (1970): a resistive tubular antenna excited by a step voltage](https://summa.unm.edu/notes/SSN/note101.pdf); [Wu & King, IEEE Trans. Antennas Propag. 13, 369 (1965): the cylindrical antenna with nonreflecting resistive loading](https://doi.org/10.1109/TAP.1965.1138429); [Liu & Sengupta, IEEE Trans. Antennas Propag. 22, 212 (1974): transient radiation from a linear antenna with nonreflecting resistive loading](https://doi.org/10.1109/TAP.1974.1140747); [Richmond, IEEE Trans. Antennas Propag. 27, 264 (1979): the admittance of an infinitely long wire of finite conductivity](https://doi.org/10.1109/TAP.1979.1142075)<br>▷ Смотреть на сайте: [Первые 53 нс: поле пересекает зазор](https://ildar-idrisov.github.io/lfphys/run.html?rec=r14_long_circuit/field&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=r14_long_circuit&screen=watch&lang=ru) · [Цепь в световую секунду](https://ildar-idrisov.github.io/lfphys/run.html?demo=r14_long_circuit&screen=circuit&lang=ru) · [Зазор и провод](https://ildar-idrisov.github.io/lfphys/run.html?demo=r14_long_circuit&screen=geometry&lang=ru) · [Кабели Ленца](https://ildar-idrisov.github.io/lfphys/run.html?demo=r14_long_circuit&screen=lenz&lang=ru)<br>Сценариев в плеере: 7<br>Та же тема на других уровнях: [s24 · Закон Ома и сопротивление проволоки](visualizations/s24_ohms_law/README.ru.md) (Школа); [s25 · Последовательное, параллельное и смешанное соединения](visualizations/s25_connections/README.ru.md) (Школа); [s27 · ЭДС и внутреннее сопротивление элемента](visualizations/s27_emf_internal_resistance/README.ru.md) (Школа); S28 · Ток в различных средах: металлы, полупроводниковый диод, электролит (Школа, в планах); U12 · Цепи: переходные процессы в RLC, векторные диаграммы, резонанс, фильтры, длинная линия (Университет, в планах); p06 · Электричество и магнетизм (Лаборатории, в планах); [s26 · Лампа в цепи](visualizations/s26_lamp_circuit/README.ru.md) (Школа); [u46 · Электроны в проводе: I = nqvA](visualizations/u46_electrons_in_wire/README.ru.md) (Университет) |

**Теория относительности** · 1

| | |
|---|---|
| <a href="docs/images/r11_thomas_3d.jpg"><img src="docs/images/r11_thomas_3d.jpg" width="300" alt="r11: Прецессия Томаса–Вигнера в 3D"></a> | **[r11 · Прецессия Томаса–Вигнера в 3D](visualizations/r11_thomas_3d/README.ru.md)**<br>Манёвр аппарата в 3D: вернувшись к покою, он находит свои гироскопы повёрнутыми — это голономия петли.<br>*Вопрос:* Как поворот гироскопов аппарата зависит от формы его петли в пространстве скоростей — за пределами плоских манёвров и в расчёте на единицу затраченной быстроты? · **Статус: гипотеза**<br>*Предшествующие работы:* Aravind, Am. J. Phys. 65, 634 (1997); [Rhodes & Semon, Am. J. Phys. 72, 943 (2004)](https://arxiv.org/abs/gr-qc/0501070); [O'Donnell & Visser, Eur. J. Phys. 32, 1033 (2011)](https://arxiv.org/abs/1102.2001); [Berry & Visser (2020)](https://arxiv.org/abs/2002.10659); [Palge & Pfeifer, Phys. Rev. A 109, 032206 (2024)](https://arxiv.org/abs/2310.08121); Osserman, Bull. Amer. Math. Soc. 84, 1182 (1978)<br>▷ Смотреть на сайте: [Прецессия Томаса: равномерное движение по окружности, γ = 1,34](https://ildar-idrisov.github.io/lfphys/run.html?rec=r11_thomas_3d/thomas&lang=ru) · [Шов мяча на сфере скоростей (неплоский, 96 разгонов)](https://ildar-idrisov.github.io/lfphys/run.html?rec=r11_thomas_3d/seam&lang=ru) · [Обычное пространство: траектория и гироскопы при прецессии Томаса](https://ildar-idrisov.github.io/lfphys/run.html?rec=r11_thomas_3d/lab&lang=ru)<br>Сценариев в плеере: 8<br>Та же тема на других уровнях: U27 · Диаграммы Минковского и парадокс близнецов (Университет, в планах) |

**Квантовая физика** · 4

| | |
|---|---|
| <a href="docs/images/r01_ab_switch_2d.jpg"><img src="docs/images/r01_ab_switch_2d.jpg" width="300" alt="r01: Когда набирается фаза Ааронова–Бома? Поток, включённый во время полёта"></a> | **[r01 · Когда набирается фаза Ааронова–Бома? Поток, включённый во время полёта](visualizations/r01_ab_switch_2d/README.ru.md)**<br>Включите поток, когда пакет проходит щели: в запусках этого мира (гипотеза, пока не воспроизведено) полосы сдвигаются примерно на половину статического сдвига и теряют контраст — как и говорит криволинейный интеграл вдоль путей.<br>*Вопрос:* Если замкнутый магнитный поток между двумя щелями меняется, пока заряженная частица летит, какой поток задаёт сдвиг полос на экране — и теряется ли что-нибудь? · **Статус: гипотеза**<br>*Предшествующие работы:* [Singleton & Vagenas, Phys. Lett. B 723, 241 (2013)](https://arxiv.org/abs/1305.1498); [Macdougall & Singleton, J. Math. Phys. 55, 042101 (2014)](https://arxiv.org/abs/1312.1405); [Macdougall, Singleton & Vagenas, Phys. Lett. A 379, 1689 (2015)](https://arxiv.org/abs/1505.01510); [Jing et al., Phys. Lett. B 774, 87 (2017)](https://doi.org/10.1016/j.physletb.2017.09.041); [Rai Choudhury & Mahajan, Phys. Lett. A 383, 2467 (2019)](https://arxiv.org/abs/1903.04138); [Wakamatsu, Ann. Phys. 477, 169984 (2025)](https://arxiv.org/abs/2406.18046); [Wakamatsu, arXiv:2511.07775 (2025)](https://arxiv.org/abs/2511.07775); [Wakamatsu, arXiv:2612.07025 (2026)](https://arxiv.org/abs/2612.07025); [Gao, Found. Phys. 55, 85 (2025)](https://arxiv.org/abs/2601.17659); [Chirkov & Ageev, arXiv:quant-ph/0201133](https://arxiv.org/abs/quant-ph/0201133); [Möllenstedt & Lenz, J. Phys. Soc. Jpn. 17 Suppl. B-II, 183 (1962)](https://www.jps.or.jp/books/jpsjs/17BII/jpsj.17sbII.183.pdf); [Caprez, Barwick & Batelaan, Phys. Rev. Lett. 99, 210401 (2007)](https://arxiv.org/abs/0708.2428); [Pawliszak, Tekielak & Zgirski, arXiv:1406.5901](https://arxiv.org/abs/1406.5901)<br>▷ Смотреть на сайте: [Целый квант потока включается, когда пакет проходит щели](https://ildar-idrisov.github.io/lfphys/run.html?rec=r01_ab_switch_2d/quantum_switched&lang=ru) · [Включение через 3 d/v после прохождения: почти ничего](https://ildar-idrisov.github.io/lfphys/run.html?rec=r01_ab_switch_2d/after&lang=ru) · [Включение за 3 d/v до прохождения: почти статический сдвиг](https://ildar-idrisov.github.io/lfphys/run.html?rec=r01_ab_switch_2d/before&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=r01_ab_switch_2d&screen=watch&lang=ru) · [Момент включения](https://ildar-idrisov.github.io/lfphys/run.html?demo=r01_ab_switch_2d&screen=switch&lang=ru) · [Нарастание](https://ildar-idrisov.github.io/lfphys/run.html?demo=r01_ab_switch_2d&screen=ramp&lang=ru) · [Реальные интерферометры](https://ildar-idrisov.github.io/lfphys/run.html?demo=r01_ab_switch_2d&screen=real&lang=ru)<br>Сценариев в плеере: 8<br>Та же тема на других уровнях: [u32 · Двухщелевой опыт](visualizations/u32_double_slit/README.ru.md) (Университет) |
| <a href="docs/images/r03_sorkin_plate_2d.jpg"><img src="docs/images/r03_sorkin_plate_2d.jpg" width="300" alt="r03: Интерференция высших порядков в реальных щелях: κ Соркина для волн материи — стенд для систематического порога"></a> | **[r03 · Интерференция высших порядков в реальных щелях: κ Соркина для волн материи — стенд для систематического порога](visualizations/r03_sorkin_plate_2d/README.ru.md)**<br>Восемь запусков ради одного числа: закройте щель отражающей стенки маской в 1 λ от пластины вместо пробки — и в расчётах этого мира (гипотеза, пока не воспроизведено) κ вырастает на два порядка.<br>*Вопрос:* Насколько велик κ, который граничные условия реальной пластины дают волнам материи при правиле Борна, — порог, который должен превзойти тест Соркина, — и как его сдвигают способ закрыть щель, стенка, a/λ и расстояние? · **Статус: гипотеза**<br>*Предшествующие работы:* [Sorkin, Mod. Phys. Lett. A 9, 3119 (1994)](https://doi.org/10.1142/S021773239400294X); [Sinha, Couteau, Jennewein, Laflamme & Weihs, Science 329, 418 (2010)](https://arxiv.org/abs/1007.4193); [De Raedt, Michielsen & Hess, Phys. Rev. A 85, 012101 (2012)](https://arxiv.org/abs/1112.2665); [Sawant, Samuel, Sinha, Sinha & Sinha, Phys. Rev. Lett. 113, 120406 (2014)](https://arxiv.org/abs/1308.2022); [Sinha, Vijay & Sinha, Sci. Rep. 5, 10304 (2015)](https://arxiv.org/abs/1412.2198); [Cotter, Brand, Knobloch, Lilach, Cheshnovsky & Arndt, Sci. Adv. 3, e1602478 (2017)](https://doi.org/10.1126/sciadv.1602478); [Barnea, Cheshnovsky & Even, Phys. Rev. A 97, 023601 (2018)](https://doi.org/10.1103/PhysRevA.97.023601); [Bach, Pope, Liou & Batelaan, New J. Phys. 15, 033018 (2013)](https://doi.org/10.1088/1367-2630/15/3/033018); [de Brito et al., Phys. Rev. A 103, 033707 (2021)](https://arxiv.org/abs/2103.02674); [Rozenman & Bush, arXiv:2611.40334 (2026)](https://arxiv.org/abs/2611.40334)<br>▷ Смотреть на сайте: [Восемь запусков ради одного числа: отношения Bach et al. при a = λ, щели закрыты пробками из стенки](https://ildar-idrisov.github.io/lfphys/run.html?rec=r03_sorkin_plate_2d/eight&lang=ru) · [Откуда берётся κ: петлевые волны пробок из материала стенки](https://ildar-idrisov.github.io/lfphys/run.html?rec=r03_sorkin_plate_2d/looped&lang=ru)<br>◎ На сайте: [Наблюдение](https://ildar-idrisov.github.io/lfphys/run.html?demo=r03_sorkin_plate_2d&screen=watch&lang=ru) · [Как закрыть щель](https://ildar-idrisov.github.io/lfphys/run.html?demo=r03_sorkin_plate_2d&screen=closing&lang=ru) · [Ширина щели](https://ildar-idrisov.github.io/lfphys/run.html?demo=r03_sorkin_plate_2d&screen=width&lang=ru) · [Стенка](https://ildar-idrisov.github.io/lfphys/run.html?demo=r03_sorkin_plate_2d&screen=wall&lang=ru) · [Окно в световом листе](https://ildar-idrisov.github.io/lfphys/run.html?demo=r03_sorkin_plate_2d&screen=window&lang=ru)<br>Сценариев в плеере: 8<br>Та же тема на других уровнях: [u32 · Двухщелевой опыт](visualizations/u32_double_slit/README.ru.md) (Университет) |
| <a href="docs/images/r12_double_slit_2d.jpg"><img src="docs/images/r12_double_slit_2d.jpg" width="300" alt="r12: Двухщелевой опыт (длинные щели, 3D): точное уравнение Шрёдингера и траектории Бома"></a> | **[r12 · Двухщелевой опыт (длинные щели, 3D): точное уравнение Шрёдингера и траектории Бома](visualizations/r12_double_slit_2d/README.ru.md)**<br>Точная волна проходит две толстые щели; траектории Бома, окрашенные по своей щели, складывают картину.<br>*Вопрос:* Где параксиальная теория двухщелевого опыта перестаёт работать для настоящих щелей конечной толщины и как метка пути и поток Ааронова–Бома меняют картину и траектории Бома? · **Статус: гипотеза**<br>*Предшествующие работы:* [Das, Deckert, Kellers, Krekels & Struyve, Ann. Phys. 479, 170054 (2025)](https://arxiv.org/abs/2211.13362); [Sanz & Borondo, Eur. Phys. J. D 44, 319 (2007)](https://arxiv.org/abs/quant-ph/0310096); [Xiao, Wiseman et al., Sci. Adv. 5, eaav9547 (2019)](https://arxiv.org/abs/1805.02059); Dürr, Nonn & Rempe, Phys. Rev. Lett. 81, 5705 (1998); [Macdougall, Singleton & Vagenas, Phys. Lett. A 379, 1689 (2015)](https://arxiv.org/abs/1505.01510)<br>▷ Смотреть на сайте: [Узкие щели a = 2λ: дифракция на большие углы, параксиальная теория не годится](https://ildar-idrisov.github.io/lfphys/run.html?rec=r12_double_slit_2d/narrow&lang=ru) · [Метка пути: спин в щели B повёрнут на 180° — полосы почти гаснут, траектории пересекают ось](https://ildar-idrisov.github.io/lfphys/run.html?rec=r12_double_slit_2d/mark180&lang=ru)<br>Сценариев в плеере: 7<br>Та же тема на других уровнях: [u32 · Двухщелевой опыт](visualizations/u32_double_slit/README.ru.md) (Университет); [s38 · Интерференция, дифракция и поляризация света](visualizations/s38_wave_optics/README.ru.md) (Школа) |
| <a href="docs/images/r13_arrival_times_2d.jpg"><img src="docs/images/r13_arrival_times_2d.jpg" width="300" alt="r13: Время прихода частицы: правила в 2D"></a> | **[r13 · Время прихода частицы: правила в 2D](visualizations/r13_arrival_times_2d/README.ru.md)**<br>Несколько правил времени прибытия на одном запуске: вдали от источника они согласны, вблизи расходятся.<br>*Вопрос:* Когда частица прибывает на детектор? Где правила времени прибытия согласны и где расходятся: вблизи источника, для цепочки пакетов, при обратном потоке, за двумя щелями? · **Статус: гипотеза**<br>*Предшествующие работы:* [Ayatollah Rafsanjani et al., Commun. Phys. 6, 195 (2023)](https://arxiv.org/abs/2301.02641); [Das & Struyve, Phys. Rev. A 104, 042214 (2021)](https://arxiv.org/abs/2105.14744); [Das, Deckert, Kellers, Krekels & Struyve, Ann. Phys. 479, 170054 (2025)](https://arxiv.org/abs/2211.13362); [Cavendish & Das, Phys. Rev. A 112, 062217 (2025)](https://journals.aps.org/pra/abstract/10.1103/332p-4nl1); [Jozani & Tumulka, Phys. Rev. Research 8, 033072 (2026)](https://arxiv.org/abs/2603.22044); [Paterek & Goussev, Phys. Rev. Lett. 136, 090202 (2026)](https://arxiv.org/abs/2511.10155)<br>▷ Смотреть на сайте: [Один пакет: все правила почти совпадают вдали от источника](https://ildar-idrisov.github.io/lfphys/run.html?rec=r13_arrival_times_2d/gauss&lang=ru) · [Близко к источнику (σz = 1λ, L = 5λ): правила расходятся](https://ildar-idrisov.github.io/lfphys/run.html?rec=r13_arrival_times_2d/near&lang=ru)<br>Сценариев в плеере: 5 |

<details>
<summary>в плане 8</summary>

**Теория относительности** · 1

* R07 · Поворот Томаса–Вигнера на единицу бюджета быстроты · *гипотеза*

**Квантовая физика** · 6

* R02 · Отложенная метка пути и её стирание для массивных частиц в пространственной двойной щели · *гипотеза*. Уже есть на другом уровне: [u32 · Двухщелевой опыт](visualizations/u32_double_slit/README.ru.md) (Университет)
* R04 · Различение правил времени прибытия за реальной пластиной · *гипотеза*
* R05 · Импульсный скалярный (электрический) эффект Ааронова–Бома: расчёты для проекта эксперимента · *гипотеза*. Уже есть на другом уровне: [u32 · Двухщелевой опыт](visualizations/u32_double_slit/README.ru.md) (Университет)
* R06 · Щель с отдачей (Эйнштейн–Бор) как точная задача двух тел · *гипотеза*
* R08 · Частичная метка пути и пересечение бомовских траекторий · *гипотеза*. Уже есть на другом уровне: [u32 · Двухщелевой опыт](visualizations/u32_double_slit/README.ru.md) (Университет)
* R09 · Щель, модулированная во времени · *гипотеза*. Уже есть на другом уровне: [u32 · Двухщелевой опыт](visualizations/u32_double_slit/README.ru.md) (Университет)

**Астрофизика и космология** · 1

* R10 · Фотонные кольца вне метрики Керра: эталон для воспроизведения · *гипотеза*. Уже есть на другом уровне: [u42 · Тень чёрной дыры Керра и её фотонные кольца](visualizations/u42_kerr_shadow/README.ru.md) (Университет)

</details>

### Лаборатории

Свободные стенды: соберите сцену, и движок рассчитает её вживую.

*Работает только с локальным сервером* ([Быстрый старт](#быстрый-старт)).

**Жидкости и газы** · 1

| | |
|---|---|
| <a href="docs/images/p04_fluids.jpg"><img src="docs/images/p04_fluids.jpg" width="300" alt="p04: Жидкости"></a> | **[p04 · Жидкости](visualizations/p04_fluids/README.ru.md)**<br>Соберите течение вокруг тел и крыльев и посмотрите на вихри, подъёмную силу и сопротивление.<br>Сценариев в плеере: 7 |

**Тепловые явления и молекулярная физика** · 1

| | |
|---|---|
| <a href="docs/images/p03_molecules.jpg"><img src="docs/images/p03_molecules.jpg" width="300" alt="p03: Частицы и молекулы"></a> | **[p03 · Частицы и молекулы](visualizations/p03_molecules/README.ru.md)**<br>Соберите вещество из атомов и посмотрите, как возникают температура, давление и фазы.<br>Сценариев в плеере: 6 |

**Квантовая физика** · 1

| | |
|---|---|
| <a href="docs/images/p02_quantum.jpg"><img src="docs/images/p02_quantum.jpg" width="300" alt="p02: Квантовые частицы"></a> | **[p02 · Квантовые частицы](visualizations/p02_quantum/README.ru.md)**<br>Соберите опыт из волновых пакетов, барьеров, щелей и полей и посмотрите на волну.<br>Сценариев в плеере: 7 |

**Астрофизика и космология** · 1

| | |
|---|---|
| <a href="docs/images/p01_gravity.jpg"><img src="docs/images/p01_gravity.jpg" width="300" alt="p01: Космос и гравитация"></a> | **[p01 · Космос и гравитация](visualizations/p01_gravity/README.ru.md)**<br>Соберите систему из звёзд, планет и чёрных дыр и посмотрите, как её движет тяготение.<br>Сценариев в плеере: 7<br>Та же тема на других уровнях: [u34 · Орбиты и часы: ОТО и Ньютон](visualizations/u34_orbits/README.ru.md) (Университет); [s11 · Тяготение и спутники: пушка Ньютона и первая космическая скорость](visualizations/s11_satellites/README.ru.md) (Школа) |

*Запланированные стенды:*

* p05 · Оптика и волны: источники, щели, линзы, зеркала, решётки, экраны (пакет B9)
* p06 · Электричество и магнетизм: заряды, токи, магниты, проводники; поля и излучение (пакет B9)
* p07 · Относительность: наблюдатели, часы, стержни, ракеты: что видит каждый (пакет B9)

<!-- END generated -->

В лаборатории сцена не подготовлена заранее: вы собираете её из палитры, меняете в любой момент, а мир считает
последствия в реальном времени. Лаборатории открываются плиткой **Лаборатории** на начальной странице; каждая
начинается со сценария (**▶ Начать**) или с сохранённого ранее файла сцены (**📂 Из файла сцены…**). Лабораториям нужен
запущенный сервер: на публичном сайте они показаны серыми.

* **Палитра и объекты**: тела, пакеты, атомы, стенки, препятствия, детекторы и датчики добавляются в текущий момент
  мира; их можно копировать и удалять; инспектор меняет параметры объекта на ходу и показывает его посчитанное
  состояние.
* **Законы на ходу**: то, что движок умеет менять в текущий момент (вязкость, шаг по времени, модель взаимодействия,
  сетку), меняется сразу; остальные законы начинают новый мир, который может забрать с собой сцену и её состояние.
* **Перетаскивание и бросок**: объект перетаскивается мышью; Shift + перетащить — бросок со скоростью руки.
* **Приборы**: каждая измеряемая величина со значением на момент бегунка; отметьте её — появится график по записи;
  выгрузка в CSV.
* **Перебор параметра**: тот же опыт от текущего момента повторяется для списка значений закона или параметра объекта в
  отдельном процессе; результат — таблица, график и CSV.
* **Файл сцены и запись**: сцену можно сохранить в файл и начать из него новый мир; запись держит последние 10 минут
  счёта (не больше 1 ГБ), а после «● Сохранять запись» — всё дальнейшее.
* Законы сохранения проверяются по ходу счёта.

## Что считается и как проверяется

* **Слои.** В ядре движка — только общепринятая физика; приближения, интерпретации, феноменологические модели и
  объявленные альтернативы лежат вне ядра, и каждая говорит, где расходится с ним
  ([`lfphys/LAYERS.md`](lfphys/LAYERS.md)). У каждого модуля есть паспорт (слой, утверждение, область применимости,
  основание, расхождения); панель плеера «Физика этого мира» перечисляет модули, которыми пользуется мир, в ядре и
  вне его.
* **Посчитано, а не нарисовано.** Всё видимое — результат счёта самого запуска; замкнутые формулы известной теории
  появляются только как эталоны в проверках. Следствие появляется, когда до него доходит время мира.
* **Проверки в каждом запуске.** Панель «Проверки: вычислено ↔ эталон» показывает каждую посчитанную в запуске величину
  рядом с её эталоном (✓ или ✗): замкнутой формулой, независимым методом или измеренным значением. Мир с изменённым
  законом помечен в верхней строке плеера плашкой «МОДИФИЦИРОВАННАЯ ФИЗИКА: …», приближение — «ПРИБЛИЖЕНИЕ: …».
* **Тесты.** Около 1600 тестовых функций: каждая функция движка сверяется с замкнутой формулой или вторым методом, для
  ключевых величин — строгие интервальные эталоны (шаровая арифметика Arb); каждая визуализация и сервер.
* **Ревью.** Новую физику проверяет рецензент, который её не писал, и на каждое замечание дан ответ: исправлено,
  отклонено с причиной или отложено в `STATUS.md`. Все 55 обработанных ревью пока внутренние (проведены в рамках
  проекта) и хранятся вместе с ответами в [`reviews/archive/`](reviews/archive/).
* **Сторонние библиотеки — только для сравнения.** 2961 сравнение с CRunDec (rundec), KerrGeoPy, tmm, QuTiP, Astropy и
  miepython: расхождений сверх допуска нет, 19 известных расхождений записаны с числами
  ([`lfphys/tests/external/RESULTS.md`](lfphys/tests/external/RESULTS.md)); разовое сравнение с решателем FDTD Meep
  ([`lfphys/sources/comparison_2026-11-04_meep.md`](lfphys/sources/comparison_2026-11-04_meep.md)).

Это исследовательский инструмент: тесты проверяют заявленные случаи в заявленных пределах, а не любую задачу. Открытые
проблемы собраны в [`STATUS.md`](STATUS.md).

## Охват и планы

Сильнее всего набор в оптике, квантовой физике и теории относительности: там он ведёт от школьных тем до
исследовательских вопросов. Для первой половины школьного курса демонстраций пока нет. Главные пробелы — по их весу в
школьных и вузовских программах — и то, что для них уже есть в движке:

| раздел | сейчас | главные пробелы | что уже есть в движке |
|---|---|---|---|
| механика | орбиты (p01, u34) | кинематика и бросок тела, законы Ньютона с трением, энергия, столкновения, вращение | точные упругие столкновения дисков и шаров (`core.md.hard`), N тел со слияниями (`core.gravity.nbody`); для твёрдых тел нужен новый модуль |
| колебания и волны | дифракция (u32, u38, r12), квантовый осциллятор (u33), электрический колебательный контур и резонанс (s46) | маятник и пружина, механические затухающие и вынужденные колебания; стоячие волны, звук, эффект Доплера | решатель уравнений Максвелла в 2D и 3D (`core.em.fdtd`, его использует r14) |
| электричество и магнетизм | цепи постоянного и переменного тока, трансформатор (s24, s25, s26, s27, s32, s46, u45, u46, r14) | силовые линии и потенциал, поле конденсатора, поля токов, индукция | цепи из сосредоточенных элементов с реальными деталями и приборами (`theories.approx.circuits`, `theories.models.circuit_devices`, `circuit_parts`, `instruments_electric`), трёхмерная магнитостатика (`core.em.magnetostatics`); поля и излучение движущихся точечных зарядов (`core.em.charges`, ещё не используется); лаборатория запланирована (`lfphys/PLAN.md`, P15.5) |
| оптика | u32, u35, u38, u43, u44, s36 | зеркала, призмы, решётки, поляризация | точные лучи через линзы (`core.optics.rays`), закон Снеллиуса и лучевые матрицы (`theories.approx.ray_optics`); лаборатория запланирована (P15.2) |
| тепловые явления | p03 | отдельные сценарии газовых законов и тепловой машины с P–V-диаграммой | поршень, термостаты, счётчики теплоты и работы и свипы p03 |
| теория относительности | u31, u34, r11, u39, u42, p01 | замедление времени и парадокс близнецов, диаграммы пространства-времени, релятивистские столкновения | `core.relativity`, `core.worldlines`, `core.lorentz`; лаборатория запланирована (P15.6) |
| квантовая и атомная физика | u32, u33, u37, r12, r13, u40, p02 | фотоэффект, эффект Комптона, спектр чёрного тела, линейчатые спектры, опыт Штерна–Герлаха, осцилляции Раби | эффект Комптона (`core.quantum.compton`) и двухуровневый атом (`core.quantum.two_level`) — оба ещё не используются; закон Планка, уровни водорода и дипольные матричные элементы |
| ядерная физика | нет | распад и период полураспада, энергия связи, деление и синтез | нет |
| астрофизика и космология | u31, u42, p01 | закон Хаббла и история расширения | фон FLRW с параметрами Planck 2018 (`core.cosmology.flrw`), ещё не используется |

Даже там, где модуль есть, демонстрацию ещё нужно придумать, собрать, проверить и отдать на ревью; порядок работ решает
автор. Планы — [`lfphys/PLAN.md`](lfphys/PLAN.md), открытые вопросы — [`STATUS.md`](STATUS.md).

## Документация

* [`visualizations/README.ru.md`](visualizations/README.ru.md) — руководство по серверу и плееру: все миры, сценарии и
  управление.
* README каждого мира — модель, проверки, приближения и тесты: u31–u44, r11–r13 и p01–p04, ссылки в таблицах выше.
* Документы для разработчиков (на английском):
  * [`visualizations/RULES.md`](visualizations/RULES.md) — правила для всех визуализаций (физика, причинность,
    изменённые законы, 3D-среда, лаборатории, языки интерфейса, аудитории, записи и сайт) и API сервера;
    [`visualizations/site/README.md`](visualizations/site/README.md) — запись демонстраций и сборка публичного сайта;
  * [`lfphys/README.md`](lfphys/README.md) — каталог модулей движка, CPU и GPU, строгие эталоны;
    [`lfphys/LAYERS.md`](lfphys/LAYERS.md) — слои; [`lfphys/PLAN.md`](lfphys/PLAN.md) — план разработки;
  * [`STATUS.md`](STATUS.md) — открытые проблемы и планы; [`reviews/`](reviews/README.md) — ревью и ответы на них;
    [`AGENTS.md`](AGENTS.md) — правила работы в репозитории; [`LANGUAGES.md`](LANGUAGES.md) — языки проекта.

## Лицензия и цитирование

Коротко:
* **Разрешено:** учёба, преподавание, академическое и исследовательское использование — бесплатно, для частных лиц,
  школ, университетов и других некоммерческих организаций.
* **Обязательно:** указывать lfphys при любом публичном использовании и цитировать его в публикациях. Всё публичное,
  что использует lfphys, — скриншот, изображение или видео его запусков, а также учебные материалы, сайт, презентация,
  видео или пост, в которые они входят, — несёт строку
  `lfphys — Ildar Idrisov — https://github.com/ildar-idrisov/lfphys` (подойдёт и адрес сайта; на уроке — один раз на
  материале, который вы показываете или раздаёте; показа работающей программы достаточно самого по себе). Научная
  публикация полученных с lfphys результатов вместо этого цитирует его с версией ([`CITATION.cff`](CITATION.cff);
  версию показывает страница плеера «Лицензия»; воспроизведённые в ней изображения подписываются
  «Ildar Idrisov, lfphys &lt;версия&gt;»). Материалы сайта (записи, постеры, рабочие листы) — под CC BY-NC-SA 4.0:
  указывайте ту же строку и эту лицензию, отмечайте свои изменения, а изменённые копии распространяйте под той же
  лицензией. Когда вы передаёте lfphys или его документацию, сохраняйте уведомления автора.
* **Запрещено:** коммерческое использование — кода кем бы то ни было без отдельного письменного соглашения;
  документации и материалов сайта — в том смысле, в каком его определяет CC BY-NC-SA 4.0
  ([`COMMERCIAL.md`](COMMERCIAL.md)); а также называть именем lfphys, целиком или частично, свой продукт, сервис, курс
  или сайт или использовать имя так, будто они исходят от проекта или одобрены им (сказать, что вы используете lfphys,
  можно).
* **На свой риск:** lfphys — исследовательский инструмент, предоставляется «как есть», без каких-либо гарантий. Вы
  используете его и его результаты на свой риск; автор не отвечает за последствия ([`LICENSE.md`](LICENSE.md) §8).

Полные условия: код — по [lfphys Research Licence 1.0](LICENSE.md), редакция от 14 ноября 2026 года (исходный код
открыт для чтения, но это не open source); документация, рисунки автора и материалы публичного сайта — по
CC BY-NC-SA 4.0 ([`LICENSE-DOCS.txt`](LICENSE-DOCS.txt)), с дополнительными разрешениями для научных публикаций
([`PUBLICATIONS.md`](PUBLICATIONS.md)); сторонние компоненты — по своим лицензиям ([`NOTICE`](NOTICE)). Участие в
разработке: [`CONTRIBUTING.md`](CONTRIBUTING.md) и [`CLA.md`](CLA.md).

Вопросы и коммерческое использование: [idrisov.sci@gmail.com](mailto:idrisov.sci@gmail.com).

Copyright (c) 2026 Ildar Idrisov.
