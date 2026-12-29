# AGENTS.md: rules for work in this repository (the lfphys engine and its visualizations)

This repository holds the physics engine `lfphys` and its interactive visualizations. It was developed inside the
owner's research tree (as `engine/`) until 2026-11-12, when it became this standalone public repository; research
projects use it only as an external library and are kept strictly apart from it (§4). Below, "`engine/`" in older text
means the root of this repository. These rules apply to every agent and session working here.

## 1. The owner's directions (verbatim, with dates)

**Visualizations (2026-10-22):**

> создай отдельную папку с визуализациями для отображения следствий по гипотезам, пропиши это в инструкциях. в ней по
> моему запросу должна создаваться подпапка и делаться визуализация в виде плеера как в проекте
> [путь к другому проекту владельца — опущен при публикации, 2026-11-12]
> с одним общим сервером для запуска разных визуализаций и вещанием в локальной сети, чтобы я мог зайти на отдельный
> порт со своего ноубтука [адрес в локальной сети]:port, выбрать одну из визуализаций и в интерактивном режиме поиграться с ней.
> плеер и сервер один в докере и единым api для всего проекта
>
> все визуализации поднимаются по запросу с браузера мною. все визуализации должны быть точно выверены и согласованы с
> общепринятой физикой, допускается только вносить изменение для исследования какого-то эффекта, например если я получил
> новое доказательство и хочу его проверить или я хочу намеренно изменить какое-нибудь известное правило/закон, чтобы
> посмотреть как все будет работать без него.
> все визуализации должны отображать результат из расчетов текущего запуска, а не из известного факта, т.е. если свет
> формирует дифракционную решетку, то она должна рисоваться как следствие запуска, а не просто появляться, потому что
> это известный факт, т.е. визуализации должны иметь четкие прифинно-следственные связи в запуске.

**Live set-up, worlds inside a run (2026-10-23):** quoted in `visualizations/RULES.md` §2.4.

**The engine (2026-10-23):** quoted in `lfphys/LAYERS.md`.

**Licence (2026-10-24):**

> по лицензии делай рекомендованный вариант:
> - Код: вариант A, плюс коммерческая лицензия по запросу.
> - Документация и визуализации: вариант B.
> - Вспомогательные файлы. Имя: Ildar Idrisov. почта: idrisov.sci@gmail.com
> укажи, что по всем вопросам или для коммерческого использования писать на почту idrisov.sci@gmail.com

**Licence review (2026-10-29):** «прочитай ревью по лицензиям и внеси правки» — the review
`reviews/archive/2026-10-29_internal_licensing/` (PolyForm Noncommercial permitted institutional use for commercial
clients and could not make citation binding), processed in its `RESPONSE.md`: the code moved to the project's own
lfphys Research Licence 1.0; the Licensor is the owner as an individual (resident in Cyprus).

**Development plan (2026-10-24):** quoted in `lfphys/PLAN.md` §0.

**Separation and 2-D slices (2026-10-24):**

> 1. Пункт 10, «моделирование в выбранном 2-D срезе» для 3-D
> оба варианта. предлагаю сделать возможность задавать как и что моделировать: либо полное 3D моделирование (может быть
> долгий и тяжелый) с возможностью исследовать любой 2D срез, либо только заданные один или несколько 2D срезов для
> ускорения, но исследовать можно только в этих срезах. помечать там, где это приближение.
> 2. проверку текстов сделаем потом, я пока не собираюсь открывать проект, он еще не готов.
> 3. lfphys - движок и визуализациями будет выделен в отдельный репозиторий, который не будет касаться базы знаний и
> прочего, текузие проекты при необходимости будут подключать lfphys как внешлюю библиотеку для исследования своей
> части вопросов. сейчас работаем вместе, т.к. для проектирования движка полезно видеть развитие исследований реальных
> проектов. но строгость разграничения нужно сохранять, чтобы код, тексты не перемешались между проектами.

**Corrections after B1: the 3-D environment (2026-10-27):** «библиотеки CUDA можно использовать. в пакету B2 не
переходи, сначала обработай мои корректировки, все реализуй и при необходимости подправь следующие запланированные
шаги.»

> в визуализации v08, и для всех остальных визуализаций, при моделировании в 3d при запуске срез по двум осям постоянно
> смещается, этого не нужно делать, он должен быть зафикварован. если мне нужно сместить срез, то я место среза задаю
> руками. автосмещение можно сделать как доп. опцию (по умолчанию выключено).
> так же при 3d моделировании я должен видеть полное 3D. на примере v08 я должен в 3d видеть заслонку с целями, проходящие
> пучки света и мишень. а при выборе среза, рядом должно появляться окно с проекцией среза. срез должен задаваться на 3D,
> не 3 строго вертикальные прокции, а заданная плоскость среза в 3D под любыми углами. плоскость среза добавляется на 3D
> с сразу появляетсяко окно с проекцией, я должен уметь поворачивать плоскость среза в 3D руками как в 3D движках
> (unreal, 3d max) и с помощью параметров. должна быть возможность добавлять до 3х плоскостей со своими окнами. при
> выделении окна на 3D подсвечивается эта плоскость, чтобы было понятно какой это срез. должны быть возможность
> включать/отключать части визуализации, например при 3D моделировании непрозрачной области, где показаны вероятности
> нахождения частиц или потоки энергии, силы взаимодействия, причем каждый элемент нужно выключать отдельно, чтобы можно
> было видеть оставшиеся части визуализации. срезы автоматически располагай в середине визуализации под углами 90
> градусов. по интерфейсу можешь смотреть на схожие продукты и перенисать опыт, но не копируй то что может быть
> запрещено (по лицензии, правам), только перенимай опыт. работать с визуализациями должно быть удобно, информативно и
> это должна быть полноценная 3D среда для исследователей на основе физического движка с разными визуализациями

**Languages, documentation, audiences, the public site (2026-11-12):**

> 1. для всего фронта сделай i18n переводы на русский и английский, по дефолту английский и переключением языка.
> 2. в readme просочились русские тексты: … все тексты пиши на своем языке, консистентно, при указании части из
> интерфейса, делай это на соответствующем языке.
> 3. добавь в Agents.md правило по поддерже документации и репозитория в актуальном структурированном состоянии,
> соблюдение соответствующего языка, если что-то добавляется то делаются соответствующие переводы не зависимо от
> текущих языков, например сейчас английский и русский, потом будут другие, когда они появятся, то нужно будет делать
> переводы для них тоже
> 4. для школьников; для студентов; для исследователей; песочницы-лаборатория - эти категории нужно оформить как
> положенно, не просто взять текущие визуализации, а подготовить по корректным учебным планам ряд визуализаций. если
> чего=то нет, то позже добавить. раздел для исследователей должен быть намного сильнее и специализированнее, не должно
> быть так, чтобы одна визуализация была и для исследователе и для школьников. нужно учитывать соответствующий уровень,
> для школьников по их программе и с более простым интерфейсом, в которых поставлены обычные рядовые эксперименты:
> магнетизм, электрический ток, прелопления света, кинетическая энергия и прочее, для студентов более сильные примеры
> например со светом тот же двухщелевой эксперимент, для исследователей узконаправленные эксперименты, которые не
> проводили и их неплохо бы изучить, например разные постановки двухщелевого эксперимента для постановки новых
> экспериментов на той же базе. а плейграунд - это свободные экспериментальные лаборатории, где любой может в силу
> своих знаний и целей исследовать разные механизмы и ставить разные эксперименты самостоятельно

> делай демы по записям на github pages, закрепи это как правило, при появлении нового нужно добавлять автоматически
> везде где нужно

> так же переработай основной интейфейс запуска, чтобы при входе было понятно что к чему, сейчас при входе сложно
> ориетироваться и выбирать визуализацию, они все накиданы в одном месте списком. все должно быть понятно без
> усложнений, и чем ниже уровень пользователя тем понятнее интерфейс и сама визуализация без сложных вариантов например
> по модицикации физики. если запуск сделан с сервера, то появляется возможность запустить реалтайм расчеты или
> воспроизвести сохраненную запись. если страница открывается с github pages, то только воспроизведение сохраненной
> записи. в github pages визуализации для школьников, студентов, исследователей работают по записям. плейграунд должен
> быть отмечен серым с информацией, что работает только с запущенного сервера. представь, что это доп материалы для
> обучения в виде визуализаций, а исследовательская часть и плейграунды для изучения сложных физических законов

**Interactive explorations and lab work for school and university (2026-11-14):**

> да, но давай разберемся как это лучше делать для школьников. там должны быть интерактивные визуализации, с которыми
> можно поизучать разное поведение визических законов, не просто одна запись. например может быть основная запись
> показывающая работу физики и интерактивная среда рассчитанная с помощью движка, но дающая в только на вебе
> возможность изменения параметров и наблюдения за результатами, интерактив уже может не обсчитываться, а только
> работать в рамках рассчитанного поведения. так же эти среды должны быть рассчитаны для проведения лабоработных работ
> для школьников. для студентов тоже самое, только уже более сложные и узконаправленные работы.
> обрати внимание на https://phet.colorado.edu/en/simulations/filter?subjects=physics&type=html
> тут уже сделано нечто подобно. не нужно точное повторение, просто обрати внимание как они строят визуализации по
> демонстрации отдельных законов, в каждой есть достаточный интерфейс с разными параметрами, которые можно менять. у нас
> пока каждая визуализация сильно перегружена разной ненужной информацией, веб визуализации не интерактивны, во многих
> не показывается суть эксперимента - либо статический результат, тогда смысла в записи нет, либо по записи непонятно
> что за эффект показан и как его интерпретировать

The same day, on the integrator's questions: sliders snap only to computed points (no interpolation of shown physics);
pilots and the rework of the existing worlds before AB1 in full; the number of pilots by the quality of the topic
(«важно не количество, а качество»). The design: `lfphys/sources/explore_2026-11-14_design.md`.

**Lab work is a bench, not a test; strict physics, no simplifications (2026-11-18)**, on the EX2 design's questions
(`lfphys/sources/explore_EX2_2026-11-18_design.md` §9):

> 1. лабораторные работы - это аналог плейграундов, только по очень узному направлению, что-то вроде стенда для
> проведения эксперимента, который можно проводить разными путями, часть из которых приведут к правильным результатам,
> часть к неправильным. это не проверочная работе, учащиеся не отвечают на вопросы и от них ничего не нужно скрывать.
> например если нужно собрать электрическую цепь и измерить напряжение в определенных точках, то они просто ее
> собирают и измеряют. задачу преподаватель может изменить, замеры и записи студенты делают отдельно и сдают
> преподавателю, а он уже сам проверяет и говорит у кого правильно получилось, у кого неправильно.
> 2. если закон Малюса нужен для u35, то нужно добавлять, мы делаем достоверные и точные симуляции. это суть движка и
> всего проекта. это не анимация и не упрощения, все должно строго считаться и соответствовать известным законам физики

The same day, on real detectors in u37 and real dispersive materials in u35:

> 1. Реальные детекторы в u37.
> если это будет ближе к реальной физике, то нужно делать.
> 2. Реальные материалы с дисперсией в u35.
> да, нужно добавить все до реальных физических явлений

**Reviews only of what is new (2026-11-28)**, after EX2b was deployed without a review:

> делай ревью не каждый раз, а частями, чтобы не проходиться по одному и тому же несколько раз или делай ревью только
> новых частей. сейчас ничего не нужно, это на будущее

**Lenses at school, and electricity for every audience (2026-11-29)**:

> предлагаю добавить в школьную програму в оптику работу с линзами. должно быть так слева на право: 2d картинка, свет от
> нее идет прямо, потом линза (можно задавать ее параметры: выпуклая/прямая/вогнутая для каждой стороны с разным
> радиусом кривизны, тип материала и показатель преломления линз), свет преломляется по правилам, проходит точку фокусе
> и картинка переворачивается. снизу должна быть полоска изменения картинки в том состоянии, в котором она сейчас
> находится, картинку можно смотреть на каждом этапе меняя положение ползунка. можно добавить еще линзы. все должно быть
> точно рассчитано, картинка должна меняться в размерах и с фокусировкой (изменение размытия, яркость, рассеяние и
> прочее), должен быть 2D и 3D режим, можно как отдельные опыты. можно поставить глаз справа поставить глаз и видеть
> картинку в том виде как она видна в зависимости от расстояний, фокусировки, параметров и состава линз.
> так же предлагаю сдобавить опыты с электричеством. должна быть простая цепь с радом стандартных элементов,
> подключением цепи к питания постоянного и переменного тока. для школьной программы простые стенды, типа
> включения/выключения лампы с отображением как течет ток, переменный ток и график выходного сигнала после фильрации
> (диод, конденсатор...) и прочее. для университетской программы цепи сложнее (трансформатор, фазовое переключение
> инвертора, мягкая коммутация, движение электронов в проводе с параметрами заряда, количества электронов, площади
> сечения для вычисления силы тока). для исследователей разные эффекты типа течение тока не по проводу (очень длинная
> цепь, снизу источник, сверху лампа, провода уходят вправо влево на большое расстояние), после включения ток должен
> очень долго течь по проводу, но лампа включается раньше, т.к. энергия не только передается по проводу.
> предлагаю это сделать сейчас или поставить в план, если что-то сейчас мешает и нужно делать другое

The owner chose «сейчас». On 2026-12-04 the owner answered the two open questions of the EX3 designs: (1) build the
time-domain thin-wire solver for the long circuit's common (antenna) mode; (2) the lenses' glass: a wide catalogue of real
glasses plus a «model glass» with free n_d and V_d, marked as an idealisation:

> 1. решатель делай. 2. да, так подходит

On 2026-12-05 the owner chose both remedies for new screens being hard to find on the site (offered after EX2b): show
the screens as tabs on a wide screen while they fit, instead of folding them into a drop-down list; and mark new screens
and worlds as «new» in the catalogue and on the start page for a limited time. To be done after the current EX3
integration pass, before EX3 is deployed:

> ок, делаем оба варианта после текущего прохода

On 2026-12-07, asked whether the EX2 screens of u34, u35 and u37 (public 2026-11-20, so still within the 30 days) are
marked «new» too, and which demonstrations come next (offered: а S46 an oscillating circuit, resonance and a
transformer; б S24, S25, S27; в p06 a free circuit editor; г S36's magnifier, isoplanatism and skew bundles; д a
university world of real lenses; е S26's «field»; ж RB1: R01 the time-dependent AB effect, R02 the delayed mark and
erasure, R03 higher-order interference), the owner answered:

> 1. … да, действуй по оговоренным правилам.
> 2. … а, б, потом ж

On 2026-12-07 the design of EX4 (`lfphys/sources/explore_EX4_2026-12-07_design.md`: S46, then S24, S25, S27) put five
questions with a recommendation each (1. the transformer's leakage field and the core without its yoke: build the 3-D
nonlinear magnetostatics `core.em.magnetostatics` in EX4; 2. LD's unpublished core data: the loop taken as
quasi-static and 0.5 mm laminations as a stated assumption with its sensitivity shown; 3. S24, S25, S27 as three
separate worlds; 4. S27's cell: the Energizer E91 AA, fresh and half discharged, plus the «artificial cell» E91 +
4.7 Ω; 5. the engine for а and б in parallel, the worlds S46 first, then S24, S25, S27, S46 shown first). The owner
answered:

> по всем вопросам - ок

On 2026-12-09, asked (1) whether to deploy EX3, first fixing s26's header (its engine panel showed «the engine's
catalogue is not available», a wrong dataset name; the fix re-records s26), and (2) whether the core of EX4 keeps the
energy-based dry-friction hysteresis model (domain-wall pinning as dry friction, Bergqvist 1997, François-Lavet et al.
2013; Rayleigh's law at small amplitudes) instead of the design's Jiles–Atherton model, whose classical equations do
not close minor loops and have no energy as a function of state (recommended by step E-K and by review R-E4a; the
iron numbers of S46 rest on it and are hypotheses until LD's core is measured), the owner answered:

> 1. поправь заголовок, потом выкладывай. 2. да

On 2026-12-10, after EX4's integration (commit ba54cf7), asked (1) whether to deploy EX4 once CI passes and (2)
whether S46's Explore «Power line» screen of the design (16 points), found missing at the integration (STATUS V56
(q)), is built before the deploy or left open, the owner answered on 2026-12-12:

> 1. да.
> 2. достроить

On 2026-12-12, after review R-S4c of the built «Power line» screen found that LD's own experiment VP3.4.5.8 uses the
same coils and cores with a 2.5 V 0.1 A lamp, 47 Ω in each lead and 8 V (the world's 12 V 5 W lamp on the 9 V supply
has no headroom, so the transformers lose at 0 and 10 Ω), and asked whether to (1) replace the lamp and bench by LD's,
(2) offer both, or (3) keep the 12 V lamp and state why, the owner answered:

> 1. заменить

On 2026-12-13, after review R-S4d (error P1) found that the «Power line» screen refuses a point only at tungsten's
melting point, so that 15 of its 19 shown points run the 2.5 V bulb at 1.5–4 × its rated power as working states
(evaporation bounds of the filament's life: about 38 s in LD's 1 : 4 step at 8 V, 108 s in its 1 : 8 step at 6 V), and
asked whether to (1) compute the filament's life from tungsten's evaporation in the engine and show a point under a
demonstration time (10 min) with a visible «a real bulb burns out within about N s», the glass brighter than rated and
the README's cells marked, (2) show a visible warning above 1.5 × the rated voltage without new physics, or (3) refuse
such points, the owner chose (in a choice dialog; the option's label, verbatim):

> Срок жизни нити (Recommended)

On 2026-12-14, after EX4 was deployed, asked «Начинать проект RB1 (R01–R03)?» (the next step of the order «а, б,
потом ж»; the design first, `lfphys/sources/explore_RB1_2026-12-14_design.md`), the owner answered:

> делай

On 2026-12-15, asked the RB1 design's four questions (§5: Q1 RB1's composition — R01 now, R03 after its far-field
floor is explained, R02 merged with R08 later; Q2 first fix the two findings in the existing engine and r12 — the two
routes' 1.7×10⁻⁴ for a static flux tube and the no-crossing reading of r12's test; Q3 every claim a hypothesis, no
«first», «settles a dispute» replaced by the computed agreement and the excluded readings; Q4 the per-world details
follow the design's defaults), each with the integrator's recommendation, the owner answered:

> согласен со всеми рекомендациями

On 2026-12-17, after R01 was deployed (`STATUS.md` V57 (h)) and the next steps were listed as waiting for the owner's
go (R03 after its far-field floor is explained; R02 with R08; a CI step for r14's built-atlas tests; R01's option C
only on a timeout), the owner answered on 2026-12-19:

> продолжай делать все по плану без остановок, у тебя есть 3 дня, если будут проблемы, то принимай решения сам

On 2026-12-25, after AB4-c was deployed (`STATUS.md` V60 (ba)), asked whether to start AB3 with S29 (the magnetic field
of currents and magnets), S30 (the Ampère force and the electric motor) and S35 (refraction) and to publish them when
their checks pass (S22, S23 with the new electrostatics after them), the owner answered:

> да, начинай AB3 с S29, S30 и S35

and the same day:

> делай все самостоятельно и правильно

On 2026-12-26, while the engine steps and S35 were being built, the owner wrote «пока новые задачи не начинай, заверши все
текущие до конца и останавливайся»; when they were finished and the merge with S29 and S30 after it was proposed, the
owner answered on 2026-12-27:

> да, объединяй и делай S29 и S30

> продолжай без остановок

On 2026-12-29, asked whether to start AB3's second part (S22, S23 with the new electrostatics), the owner answered:

> продолжай без остановок.
> ты тратишь много минут в github action, работай как обычно, но запускай CI для разворачивания на сервере один раз в неделю, этого достаточно. ты сейчас тратишь минуты CI после добавления каждой фичи, а я проверяю на сайте это максимум раз в 1-2 недели

So GitHub Actions run only for a deploy, at most once a week and only when there is something new; every test is run
locally, in Docker, before a commit (`.github/workflows/pages.yml` starts only by hand).

The same day, after a count of the plan by worlds (68 not built), the owner set the order of importance:

> учитывай, что твоя самая главная задача не сделать стенды для обучения, а на их основе допилить хороший физический движок, который будет полным. обучающие материалы - это побочный продукт, который потом будет пересмотрен или переделан. так что можешь разделить план на основную часть, которая закрывает полноту физики в движке

So the plan's main part is the completeness of the engine's physics (`lfphys/PLAN.md`); a world is built where it proves a
part of the engine, and is kept lean.

After a first division of the plan and its estimate, the same day:

> продолжай без остановок по новому плану

## 2. Layout

| path | content |
|---|---|
| `lfphys/` | the physics engine (Python package `lfphys`): layers `LAYERS.md`, catalogue `README.md`, plan `PLAN.md`, sources `sources/`, tests `tests/` |
| `visualizations/` | one server and one player in Docker (port 8479) and one folder per visualization, named by its audience and plan id: `sNN_<slug>/` (school), `uNN_<slug>/` (university), `rNN_<slug>/` (research), `pNN_<slug>/` (laboratories; old `vNN_` ids are aliases in `server/lfviz/registry.py`); the planned items `planned.json`; rules and API `RULES.md`, owner guide `README.md` (English) and `README.ru.md` (Russian); the player's 3-D environment `player/js/scene3d.js`, `player/js/slices.js`; third-party code only in `player/vendor/` (three.js, MIT, unmodified) |
| `visualizations/site/` | the public site's scripts (`RULES.md` §9, §10, `site/README.md`): the offline recorder `record.py`, the screens' atlases `atlas.py` (Explore and Lab work; called by `record.py` after a world's recordings), `plan.py` (the recordings' keys and states, CI's matrix), for the worlds CI records in parts (`plan.py`'s `SPLIT`) `part.py` (one part: the recordings or one atlas) and `merge.py` (the parts put together in the build job), the static build `build.py` and its check `check.py`, the browser tests' toy-world recordings and atlases `fixtures.py`, the «new» badge's list `news.py`, the READMEs' generated catalogue `readme.py`, the pictures `posters.mjs` (into `docs/images/`); its GitHub Actions workflow is `.github/workflows/pages.yml` (active since 2026-11-14; it deploys only when started by hand with `deploy: true`) |
| `visualizations/recordings/` | the demonstrations' recordings made by `site/record.py` (`<world>/index.json`, `<world>/<rec>.<hash8>.lfrec.gz`) and the atlases of their screens made by `site/atlas.py` (`<world>/atlas/<atlas>/`: the manifest `atlas.<hash8>.json`, `base.<hash8>.lfpt.gz`, the points `p<i>.<hash8>.lfpt.gz`; `visualizations/RULES.md` §10); git-ignored, like `runs/`; served at `/recordings/` and played by the start page's "▷ Recording", the screen buttons, `/run?rec=<world>/<rec>` and `/run?demo=<world>&screen=<id>` |
| `reviews/` | independent reviews of the engine and the visualizations, rules and registry `reviews/README.md` |
| `STATUS.md` | the one place for open problems and plans of the engine and the visualizations |
| `LICENSE.md`, `LICENSE-DOCS.txt`, `NOTICE`, `COMMERCIAL.md`, `CITATION.cff`, `CONTRIBUTING.md`, `CLA.md`, `PUBLICATIONS.md` | licence (code: the lfphys Research Licence 1.0, text of 14 November 2026, `LicenseRef-lfphys-Research-1.0` — noncommercial research only, citation required, public use carries the line `lfphys — Ildar Idrisov — https://github.com/ildar-idrisov/lfphys` (§5A), the name not licensed; documentation and the public site's materials: CC BY-NC-SA 4.0 with additional permissions for scholarly publications; commercial use only by a separate written agreement), citation, contribution terms and the contributor agreement; copies in `lfphys/` and `visualizations/` |

## 3. Rules

1. **Visualizations live in `visualizations/`.** A new visualization is a new subfolder `sNN_`/`uNN_`/`rNN_`/`pNN_<slug>/` (its audience and plan id) made on the
   owner's request; the one server and the one player serve all of them through one API (`visualizations/RULES.md`).
   Runs start only from the owner's browser.
2. **Computed, not drawn.** Every visible consequence is computed by the current run from its inputs. Closed forms of
   the known theory appear only as references in the run's checks, next to the computed value.
3. **Causality.** Consequences are revealed when the run's time reaches them; actions act at the current event and
   pending consequences are recomputed; the past is not rewritten.
4. **Accepted physics unless explicitly modified.** A changed law is a named world parameter with a `standard` value;
   such a world is flagged "modified physics" everywhere. Laws and initial conditions are fixed per world (a new
   world starts inside the same run), except a playground's laws that the engine can change at the current moment:
   those are live (owner, 2026-11-04; `visualizations/RULES.md` §2.4, §6); the set-up an experimenter can change is live and applies at once
   (`visualizations/RULES.md` §2.4).
5. **Physics in the engine, verified before use.** A visualization is a wrapper over `lfphys`. The engine's core holds
   only established physics; theories that disagree with it or with each other sit outside the core
   (`lfphys/LAYERS.md`). Every function is tested against a closed form or a second method; approximations are stated
   in the visualization's README.
6. **Reviews.** New physics gets a review by a different agent in `reviews/`. The author of a review never processes
   it (owner, 2026-10-15: «тот кто пишет ревью - не обрабатывает его»); processing is finding by finding in
   `RESPONSE.md`, then the folder moves to `reviews/archive/` (`reviews/README.md`).
7. **One place for problems.** A problem found is fixed, or recorded once in `STATUS.md` here. READMEs point to it.
8. **Licence-clean code (owner, 2026-10-24).** The owner's words (verbatim): «при разработке не используй сторонние
   библиотеки с лицензиями закрытыми для коммерческого применения, если такие нужны, то пиши свою релизацию так чтобы
   код был лицензионно чист для установки любой своей лицензии» and «сравнения со сторонними библиотеками для проверки
   точность движка, используй сторонние библиотеки только для тестов сравнения». So: no third-party code is copied in
   unless permissive (MIT, BSD, Apache-2.0, ISC, PSF, zlib, public domain); runtime dependencies are permissive or weak
   copyleft used unmodified as separate libraries; libraries under strong copyleft, noncommercial or proprietary
   licences appear only in comparison tests, and only where their own licences allow that use; anything else is reimplemented from published descriptions.
   The owner, 2026-11-10 (verbatim): «давай разрешим подобные тесты на любых лицензиях, но только для сравнения нашего
   результата со сторонними. все эти модули должны запускаться в одном отдельном контейнере и храниться отдельно и только
   временно для разового запуска. в репозиторий не заливать, импользовать по необходимости. … когда Meep перестает быть
   нужным, то удаляешь его. запускать подобный код с лицензией gpl не запрещается, главное не внедрять его в проект на
   постоянке», and the same day: comparisons with permissively licensed libraries stay in the repository. So two tiers:
   permissive libraries (MIT, BSD, Apache-2.0, …) are compared in `lfphys/tests/external` and its image
   `lfphys-ext`; copyleft, restricted or unclear licences only in a one-off run — the script kept outside the
   repository, a throwaway image of its own, the licence's terms of use (not only of distribution) checked first, a dated
   record of the set-up and results committed as `lfphys/sources/comparison_<date>_<library>.md`, the script and the image
   deleted when the library is no longer needed (`lfphys/tests/external/README.md` §1). Every source
   file keeps its SPDX lines; `NOTICE` travels with every copy (`CONTRIBUTING.md`). One category is admitted as a
   platform runtime: the NVIDIA CUDA libraries for the optional GPU backend (NVIDIA EULA: commercial use permitted,
   redistribution only of the listed files, unmodified, inside an application); the engine imports CuPy only inside a
   function and runs entirely without them. The owner confirmed this category on 2026-10-27: «библиотеки CUDA можно
   использовать». The audit and its test: `lfphys/sources/dependencies.md`,
   `lfphys/tests/test_licences.py`.
9. **Docker only.** Build, run and test in Docker (`visualizations/docker/`, commands in `visualizations/README.md`),
   from the repository root. On the owner's development host GPU work (plan item P11) runs only on GPU 0 (its GPU 1 is
   faulty; pinned by `LFPHYS_GPU_PCI` in the git-ignored `visualizations/docker/.env`), with a lowered power limit for
   long runs (that host overheats under full load). Never touch the host's CUDA or git config.
   Run records stay in `visualizations/runs/` (git-ignored).
10. **Working mode for the plan.** `lfphys/PLAN.md` §1a, the completeness of the engine, comes first and runs batch after
    batch without a stop (owner, 2026-12-29). The second part (worlds, screens, lessons) is done in batches of three
    items: implementation with tests, an independent review and its processing, a report to the owner and a discussion;
    there the next batch starts only on the owner's go.
11. **Practice.** Verify quotations and numbers against the source before building on them. Unreproduced claims are
    hypotheses. Give every reported result a status tag: [useful] / [neutral] / [weakens] / [error in earlier].
    Persist background work to files. Stop processes by PID or container name, never with `pkill -f`. Never put the
    owner's e-mail or any personal identifier into requests to external services (only into this project's own
    licence and citation files, as the owner asked). Code and developer documentation in English; user documents in
    every language of `LANGUAGES.md` (rule 13); reports to the owner in Russian; a question from the owner is answered first, implied work is not started without a go.

12. **The repository and its documentation stay current and structured (owner, 2026-11-12).** Every change updates,
    in the same commit, every document it makes stale: the READMEs (the front page and every guide), `STATUS.md`,
    `lfphys/PLAN.md`, `visualizations/RULES.md`, the catalogues of modules and visualizations. Nothing is left that
    contradicts the code; documents keep their structure (one place per kind of fact, links instead of copies).
13. **Languages (owner, 2026-11-12).** The supported languages are listed in `LANGUAGES.md` (now: English — the
    default — and Russian). Everything a user reads — the player's interface and every message the server sends to it,
    the README and every user guide, the public site — exists in every supported language, each text written in its
    own language throughout (no words of another language leaking in) and consistent across languages. A document that
    names a part of the interface uses that part's label in the document's language. Anything added — a world, a
    preset, a check, a message, a document — is added with its translations into every supported language; a language
    added later gets translations of everything. Developer texts (code, comments, docstrings, `RULES.md`,
    `STATUS.md`, `PLAN.md`, reviews, sources) are in English. The i18n catalogues and their completeness tests are
    the mechanism (`visualizations/RULES.md`).
14. **Four audiences (owner, 2026-11-12).** The demonstrations are organised as the owner put it: for school
    students (their curriculum, ordinary experiments, a simpler interface), for university students (stronger
    experiments of the university courses), for researchers (specialised experiments not done before, worth studying —
    e.g. new set-ups of the double slit), and playgrounds (free laboratories). A visualization belongs to one audience;
    a topic that serves several audiences gets a visualization per audience at its level. The plan: `lfphys/PLAN.md` P17.
15. **Demonstrations on the public site from recordings; everything new registered everywhere automatically (owner,
    2026-11-12).** The public site (GitHub Pages) plays recorded runs of the demonstrations in the browser without a
    server; the playgrounds, which compute live, run locally (Docker, GPU optional). Whatever is added — a world, a
    preset, an audience entry, a language — appears without manual bookkeeping everywhere it belongs: the catalogue,
    the README and the guides in every language (with its picture), the site with its recordings, the translations.
    The registry of worlds and the site's build generate these from one source, and a check fails when anything is
    missing (`visualizations/RULES.md`).
16. **The start page: audience first, simpler for lower levels (owner, 2026-11-12).** The entry page leads by
    audience (school, university, research, playgrounds), framed as learning materials, with research and playgrounds
    for studying the harder laws. The lower the level, the simpler the interface and the visualization: no modified
    physics or advanced options for school. Served by a local server, a demonstration offers a live computation or a
    saved recording; on the public site only recordings play, and the playgrounds are shown greyed out with a note that
    they work only with a running server.

## 4. Boundary with the research projects (owner, 2026-10-24)

The engine is a library that research projects use; it is not part of their research record, and their texts are not
part of it.

1. **Nothing from the research projects enters `engine/`.** No file here imports, reads or links research code, notes,
   knowledge-base items, research status items or drafts. A research result reaches the engine only as a published
   reference, or as a hypothesis the owner states for a visualization (its formula and parameters written here, with
   its status: hypothesis). `lfphys/tests/test_boundary.py` checks the obvious markers.
2. **Research projects use the engine only as an external library**: `import lfphys` with `engine/lfphys` on the path
   (or installed from it), never by copying engine code into their folders and never by writing their notes into
   `engine/`. A change the research needs is made here, under these rules (tests, review), and used from there.
3. **Separate records.** Open items, plans and reviews of the engine live here (`STATUS.md`, `lfphys/PLAN.md`,
   `reviews/`); the research project keeps only pointers to `engine/`. Commits keep engine changes and research changes
   apart.
4. The owner's log of how AI work is steered is part of the owner's methodology, kept outside `engine/`; engine files
   do not refer to it.
