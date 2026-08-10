# July 31 2026
  * Test: 10000 lass alerts on arbutus VM instance with 100 gb default volume, lassbroker is local to fastdb instance, fastdb deployed with docker compose
    * run python src/services/brokerconsumer.py tests/services/brokerconsumer_lass.yaml
        * time: 53s for 10000 alerts = 188.68 alerts/s
            * store time and wrangle time seem a lot longer

# Aug 3
  * sourceimporter with 60000 alerts: 485 s
  * sourceimporter with 10000 alerts: 50 s

# Aug 4
  * batch alerts with lass to avoid ram running out
    * `lass -n 1000000 -b 10000`
    * takes a few seconds for the consumer to start downloading alerts
  * brokerconsumer && sourceimporter. Kinda ran out of disk space and crashed during sourceimporter
    * But unsure of amount of alerts, interrupted it when the disk space starting running out
    * about 17 minutes to ingest the alerts according to log. 
    * seems like source importer was taking a lot longer, especially on the thumbnail step?
    * `python src/services/source_importer.py -v -c fastdb_lass_test 2> /logs/source_importer.log`
      * Need to use -v for verbose logging and 2> to pipe stderr

# Aug 5
  * actually ingested 1 million alerts, and checked the size of the mongo collection was 1 million
  * start 2026-08-05 15:04:12 
  * end   2026-08-05 16:45:12
  * About 1 hour 40 mins to ingest 1 million alerts
  * implies approx 11.6 hours just to injest 7 million alerts

# Aug 6
  * the cutouts take a long time with sourceimporter. 
  * All the object and source rows are done in about 6 minutes
  * mongo's RAM usage is quite high, hovering around 14 gb while postgres is at 3gb (32 gb total)
  * unstable performance of sourceimporter

# Aug 10
  * 100,000 alert test. Both brokerconsumer and sourceimporter completed without issues.
