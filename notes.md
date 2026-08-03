## July 31 2026

### Test: 10000 lass alerts on arbutus VM instance with 100 gb default volume, lassbroker is local to fastdb instance, fastdb deployed with docker compose
    * run python src/services/brokerconsumer.py tests/services/brokerconsumer_lass.yaml
        * time: 53s for 10000 alerts = 188.68 s
            * store time and wrangle time seem a lot longer
