# monitoring

Стек наблюдаемости для практической работы № 14: Prometheus, Grafana, Node
Exporter и cAdvisor, запускаемые через Docker Compose. Учебный контейнер
`monitoring-demo` используется только как источник контролируемой нагрузки.

## Состав

- `compose.yml` — четыре службы мониторинга и контейнер `demo`; тома
  `prometheus-data` и `grafana-data` хранят метрики и базу Grafana;
- `prometheus.yml` — интервал опроса 15 с, хранение 7 суток / 1 ГБ, задания
  `prometheus`, `node`, `cadvisor`;
- `datasources.yml` — автоматическое подключение источника Prometheus к Grafana
  (провижининг, uid `prometheus-lab`);
- `dashboard.json` — экспорт дашборда «DevOps VM — Максимов» с пятью панелями;
- `ci/capture.py` — служебный скрипт снятия скриншотов в CI.

## Запуск на VM

```bash
cd ~/monitoring
sudo docker compose config -q
sudo docker compose run --rm --no-deps --entrypoint /bin/promtool \
  prometheus check config /etc/prometheus/prometheus.yml
sudo docker compose up -d
sudo docker compose ps
```

Все интерфейсы слушают только `127.0.0.1`; доступ с управляющего узла
осуществляется через SSH-туннель:

```bash
ssh -i ~/.ssh/devops_vm -N -o ExitOnForwardFailure=yes \
  -L 127.0.0.1:9090:127.0.0.1:9090 \
  -L 127.0.0.1:3000:127.0.0.1:3000 devops@192.168.56.101
```

Первый вход в Grafana — `admin` / `admin`, после чего задаётся новый пароль.
Пароль и содержимое томов в Git не добавляются.

## Остановка

`sudo docker compose down` останавливает контейнеры и сохраняет тома.
`down -v` удаляет тома и вместе с ними историю метрик и базу Grafana.

## Адаптация окружения

На учебном хосте нет локальной VM и Docker, поэтому эксперимент выполняется на
GitHub-hosted runner `ubuntu-24.04`, который совмещает управляющий и управляемый
узлы: все службы слушают loopback, а `ci/capture.py` снимает эквивалент
локальных скриншотов. Конфигурация и порядок действий соответствуют методичке.
