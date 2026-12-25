Utilities and tools for benchmarking CADC's [youcat](https://ws-uv.canfar.net/youcat/) database

```
usage: benchcat [-h] [-b BATCHES] [-n NUMROWS] [--redact-cutouts] {plot} ...

▄ ▄▖▖ ▖▄▖▖▖▄▖▄▖▄▖   /\_/\
▙▘▙▖▛▖▌▌ ▙▌▌ ▌▌▐   ( ═｡═ )___
▙▘▙▖▌▝▌▙▖▌▌▙▖▛▌▐   |══════════|
Benchmark and stress test CADC's YouCat

positional arguments:
  {plot}
    plot                Plot benchmarking results from a JSON file

options:
  -h, --help            show this help message and exit
  -b, --batches BATCHES
                        Number of batches of rows to generate (default: 5)
  -n, --numrows NUMROWS
                        Number of rows to generate in each batch (default: 20)
  --redact-cutouts      Redact cutouts to drastically reduce row size. (default: False)
```

## Installation 

```bash
git clone https://github.com/CanDIAPL/benchcat.git
cd benchcat
pip install . # or `uv pip install .`
```

## Usage examples

### Setup

Benchcat requires authentication to push to CADC's youcat. After installing the `cadctap` package (e.g. `pip install cadctap`) use the `cadc-get-cert` tool to authenticate.

Once authenticated, the benchmark table can be created on youcat with 

```bash
$ cadc-tap create CanDIAPL.benchcat benchcat.xml
```

Now, running: 

```bash
$ benchcat
```

starts a benchmark run and posts 100 simulated rows in batches of 20 to the `CanDIAPL.benchcat` table on youcat, saves a figure in `results/` as well as benchmarking data in a JSON file. 

`benchcat` will also create and log the run in `logs/benchat.log`.

To do more serious testing, use the `-n` and `-b` options to set the number of rows per batch and the number of batches, respectively:

```bash
$ benchcat -n 50000 -b 20 --redact-cutouts # push 1 million rows with redacted mock cutouts
```

> **Note:** Leave out `--redact-cutouts` to dramatically increase the size and mock a large bandwidth test.
> This will also greatly increase the duration of the test.

## Schema

Please see [`benchcat.xml`](benchcat.xml) for the schema definition of the `CanDIAPL.benchcat` table.
