Utilities and tools for benchmarking databases like FASTDB and CADC's YouCat

```
usage: benchcat [-h] [-b BATCHES] [-n NUMROWS]

▄ ▄▖▖ ▖▄▖▖▖▄▖▄▖▄▖
▙▘▙▖▛▖▌▌ ▙▌▌ ▌▌▐
▙▘▙▖▌▝▌▙▖▌▌▙▖▛▌▐
Benchmark and stress test CADC's YouCat

options:
  -h, --help            show this help message and exit
  -b, --batches BATCHES
                        Number of batches of rows to generate (default: 5)
  -n, --numrows NUMROWS
                        Number of rows to generate in each batch (default: 100)

```

```bash
$ benchcat
```

Posts to CanDIAPL.lassbench, saves a figure in `results/` as well as benchmarking data in a JSON file.
