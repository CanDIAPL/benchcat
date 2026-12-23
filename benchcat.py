import argparse
import os
from pympler import asizeof
import matplotlib.pyplot as plt
from statistics import mean
from cadcutils import net
from cadctap import CadcTapClient
import time, datetime
from cadctap.core import TABLE_LOAD_CAPABILITY_ID, TABLE_UPDATE_CAPABILITY_ID
import lass
import io, csv, json
import xml.etree.ElementTree as ET
import logging


logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s.%(msecs)03d - %(levelname)s ] %(message)s",
    filename='logs/benchcat.log',
    datefmt='%Y-%m-%d %H:%M:%S',
    force=True # cadctap does some logging stuff, this silences it
)
log = logging.getLogger(__name__)

terminal_handler = logging.StreamHandler()
terminal_handler.setFormatter(logging.getLogger().handlers[0].formatter)
log.addHandler(terminal_handler) # Log to terminal as well


CERT = os.path.expanduser('~/.ssl/cadcproxy.pem')
TABLE = 'CanDIAPL.lassbench'
GROUP = 'ivo://cadc.nrc.ca/gms?CanDIAPL-YouCat-RW'

client = CadcTapClient(
    net.Subject(certificate=CERT),
    resource_id='ivo://cadc.nrc.ca/youcat'
)

# create_table(TABLE, 'lassbench.xml')
def create_table(table, xmlschemafile):
    client.create_table(table, xmlschemafile)
    client.set_permissions(
        TABLE,
        read_anon=True,
        read_only=GROUP,
        read_write=GROUP
    )


def get_table_count(table):
    """SELECT COUNT and return the count and time elapsed during the query."""
    outbuff = io.BytesIO()
    ti = time.perf_counter()
    client.query(
        f"SELECT COUNT(*) FROM {table}",
        output_file=outbuff
    )
    tf = time.perf_counter()
    xml_data = outbuff.getvalue().decode('utf-8')
    root = ET.fromstring(xml_data)
    ns = {"vo": "http://www.ivoa.net/xml/VOTable/v1.3"} # url from the head of the xml response
    count = int(root.findtext(".//vo:TD", namespaces=ns))
    return count, tf-ti

def postalerts(numalerts=20, date="", redact_cutouts=False):
    log.info(f"Generating {numalerts} alerts...")
    alerts, _ = lass.generate(numalerts=numalerts, verbose=False)
    log.info(f"Generated {numalerts} alerts.")
    csvbuffer = io.StringIO() # write the csv in memory to save writing to disk
    csvwriter = csv.writer(csvbuffer)

    avg_rowsize_kb = 0
    csvwriter.writerow([
        'ra',
        'dec',
        'obs_time',
        'diasourceid',
        'diaobjectid',
        'cutoutDifference',
        'cutoutTemplate',
        'cutoutScience'
    ])
    for i, alert in enumerate(alerts):
        if not redact_cutouts:
            cutoutDifference = str(alert['cutoutDifference'])
            cutoutTemplate = str(alert['cutoutTemplate'])
            cutoutScience = str(alert['cutoutScience'])
        elif redact_cutouts:
            cutoutDifference = f"<redacted {asizeof.asizeof(str(alert['cutoutDifference']))} bytes>"
            cutoutTemplate = f"<redacted {asizeof.asizeof(str(alert['cutoutTemplate']))} bytes>"
            cutoutScience = f"<redacted {asizeof.asizeof(str(alert['cutoutScience']))} bytes>"

        row = [
            alert['diaSource']['ra'],
            alert['diaSource']['dec'],
            date,
            alert['diaSourceId'],
            alert['diaObject']['diaObjectId'],
            cutoutDifference,
            cutoutTemplate,
            cutoutScience
        ]
        csvwriter.writerow(row)
        rowsize_kb = asizeof.asizeof(row) / 1024
        avg_rowsize_kb = (avg_rowsize_kb + rowsize_kb) / 2
    # csvwriter.writerows(tablerows)
    # avg_rowsize_kb = mean([asizeof.asizeof(l) for l in tablerows]) / 1024

    # bypass client.load so we don't have to write the CSV file to disk before sending
    t_ipost = time.perf_counter()
    batchsize_kb = asizeof.asizeof(csvbuffer.getvalue()) / 1024
    client._tap_client.post(
        (TABLE_LOAD_CAPABILITY_ID, TABLE),
        headers={'Content-Type': "text/csv"},
        data=csvbuffer.getvalue(),
        timeout=3000 # 50 minutes
    )
    csvbuffer.close() # free the memory
    t_fpost = time.perf_counter()
    elapsed = t_fpost - t_ipost

    return elapsed, batchsize_kb, avg_rowsize_kb


def print_elapased(ti, tf, lbl=""):
    print(f"{lbl} Elapsed: {tf - ti:.6f} seconds")

def log_elapsed(dt, lbl=""):
    log.info(f"{lbl} elapsed: {dt:.5f} seconds")

def plot_bench_data(benchdata, date='', show=False, save=True):
    plt.figure(figsize=(10,7))
    plt.plot(benchdata['counts'], benchdata['dt_posts'], marker='.', label="Time to upload")
    plt.plot(
        benchdata['counts'],
        benchdata['dt_counts'],
        marker='X',
        label="Time to query count",
        zorder=-1
    )
    plt.legend()
    plt.xlabel("Number of rows", size='large')
    plt.title(
        f"YouCat Table: {TABLE} Batches: {benchdata['batches']} Batchsize: {benchdata['batchsize']}",
        fontsize='x-large'
    )
    plt.ylabel("Duration (s)", size='large')

    avg_data_rate = mean(benchdata['batchsizes_kb']) / mean(benchdata['dt_posts'])
    avg_row_rate = avg_data_rate / mean(benchdata['avg_rowsizes_kb'])
    plt.text(
        0.01, 0.8,
        (
            f"Results ({date}):\n"
            f"Average batch size (kb): {mean(benchdata['batchsizes_kb']):.3f}\n"
            f"Average row size (kb)  : {mean(benchdata['avg_rowsizes_kb']):.3f}\n"
            f"Average upload rate: {avg_data_rate:.3f} kB/s\n"
            f"Average row rate: {avg_row_rate:.1f} rows/s"
        ),
        size='large',
        weight='bold',
        transform=plt.gca().transAxes
    )
    plt.grid()
    plt.tight_layout()
    if show: plt.show()
    if save: plt.savefig(f"results/benchresult-{date}.png")
    log.info(f"Saved figure to results/benchresult-{date}.png")

class RawAndDefaultsHelpFormatter( # ty https://stackoverflow.com/questions/61324536/
    argparse.RawDescriptionHelpFormatter, argparse.ArgumentDefaultsHelpFormatter
):
    pass

#  /\_/\
# ( ═｡═ )___
# |═════════|
def main():
    parser = argparse.ArgumentParser(
        "benchcat",
        description="""
▄ ▄▖▖ ▖▄▖▖▖▄▖▄▖▄▖   /\\_/\\
▙▘▙▖▛▖▌▌ ▙▌▌ ▌▌▐   ( ═｡═ )___
▙▘▙▖▌▝▌▙▖▌▌▙▖▛▌▐   |══════════|
Benchmark and stress test CADC's YouCat""", # minikwi font
    formatter_class=RawAndDefaultsHelpFormatter
    )
    parser.add_argument(
        "-b",
        "--batches",
        type=int,
        default=5,
        help="Number of batches of rows to generate"
    )
    parser.add_argument(
        "-n",
        "--numrows",
        type=int,
        default=20,
        help="Number of rows to generate in each batch"
    )
    parser.add_argument(
        '--redact-cutouts',
        action='store_true',
        help="Redact cutouts to drastically reduce row size."
    )

    subparsers = parser.add_subparsers(dest='plot')
    plot_parser = subparsers.add_parser("plot", help="(Re-)Plot benchmarking results from a JSON file and quit")
    plot_parser.add_argument(
        "resultsjson",
        type=str,
        help="Path to JSON benchmark results file"
    )
    args = parser.parse_args()
    # print(args)
    if not os.path.isdir('logs'):
        os.mkdir('logs')

    if args.plot:
        with open(args.resultsjson) as file:
            date = args.resultsjson.split('benchdata-')[1].split('.')[0]
            benchdata = json.load(file)
            plot_bench_data(benchdata, date)
        exit()

    batchsize, batches = args.numrows, args.batches
    total_rows = batchsize*batches
    date = str(datetime.datetime.now().replace(microsecond=0)).replace(" ", "_")
    log.info(f"Posting {total_rows} rows in {batches} batches of {batchsize} to {TABLE} on youcat")

    benchdata = {
        'batchsize': batchsize,
        'batches' : batches,
        'dt_posts': [], # s
        'dt_counts': [], # s
        'counts': [],
        'batchsizes_kb': [],
        'avg_rowsizes_kb': []
    }
    for i in range(batches):
        dt_post, batchsize_kb, avg_rowsize_kb = postalerts(
            numalerts=batchsize,
            date=date,
            redact_cutouts=args.redact_cutouts
        )
        log_elapsed(
            dt_post,
            f"Batch {i+1}/{batches}: Posting (_tap_client.post) {batchsize} alerts ({batchsize_kb=:.3f} {avg_rowsize_kb=:.3f})"
        )
        count, dt_count = get_table_count(TABLE)
        log_elapsed(dt_count, "Count query")
        log.info(f"Table {TABLE} has {count} rows")

        for l, dat in zip(
            ['dt_posts', 'dt_counts', 'counts', 'batchsizes_kb', 'avg_rowsizes_kb'],
            [dt_post, dt_count, count, batchsize_kb, avg_rowsize_kb]
        ):
            benchdata[l].append(dat)

    if not os.path.isdir('results'):
        os.mkdir("results")

    with open(f"results/benchdata-{date}.json", "w") as file:
        json.dump(benchdata, file, indent=2)
        log.info(f"Saved data to {file.name}")

    plot_bench_data(benchdata, date)
