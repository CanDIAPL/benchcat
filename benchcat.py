import argparse
import os, sys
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
    filename='logs/bench-youcat.log',
    datefmt='%Y-%m-%d %H:%M:%S',
    force=True # cadctap does some logging stuff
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

def postalerts(numalerts=20):
    log.info(f"Generating {numalerts} alerts...")
    alerts, _ = lass.generate(numalerts=numalerts, verbose=False)
    log.info(f"Generated {numalerts} alerts.")
    csvbuffer = io.StringIO() # to save writing to disk
    csvwriter = csv.writer(csvbuffer)

    tablerows = [['ra', 'dec', 'obs_time', 'diasourceid', 'diaobjectid']]
    for alert in alerts:
        tablerows.append([
            alert['diaSource']['ra'],
            alert['diaSource']['dec'],
            '2026-11-24T03:12:45.000',
            alert['diaSourceId'],
            alert['diaObject']['diaObjectId']
        ])
    csvwriter.writerows(tablerows)
    avg_rowsize_kb = mean([sys.getsizeof(l) for l in tablerows]) /1024

    # bypass client.load so we don't have to write the CSV file to disk before sending
    t_ipost = time.perf_counter()
    postdata = csvbuffer.getvalue()
    batchsize_kb = sys.getsizeof(postdata) / 1024
    client._tap_client.post(
        (TABLE_LOAD_CAPABILITY_ID, TABLE),
        headers={'Content-Type': "text/csv"},
        data=postdata
    )
    t_fpost = time.perf_counter()
    elapsed = t_fpost - t_ipost
    # print_elapased(t_ipost, t_fpost, f"_tap_client.post ({numalerts} alerts)")


    # client.load(TABLE, ['testdata.csv'], fformat='csv')
    # sys.stdin = csvbuffer.getvalue()
    return elapsed, batchsize_kb, avg_rowsize_kb

def print_elapased(ti, tf, lbl=""):
    print(f"{lbl} Elapsed: {tf - ti:.6f} seconds")

def log_elapsed(dt, lbl=""):
    log.info(f"{lbl} elapsed: {dt:.5f} seconds")

def plot_bench_data(benchdata, date):
    plt.plot(benchdata['counts'], benchdata['dt_posts'], label="Time to upload")
    plt.plot(benchdata['counts'], benchdata['dt_counts'], label="Time to query count")
    plt.legend()
    plt.xlabel("Number of rows")
    plt.title(f"YouCat Table: {TABLE} Batches: {benchdata['batches']} Batchsize: {benchdata['batchsize']}")
    plt.ylabel("Duration (s)")
    plt.text(
        0.01, 0.2,
        (
            f"Average batch size (kB): {mean(benchdata['batchsizes_kb']):.3f}\n"
            f"Average row size (kB)  : {mean(benchdata['avg_rowsizes_kb']):.3f}"
        ),
        transform=plt.gca().transAxes
    )
    plt.tight_layout()
    plt.savefig(f"results/benchresult-{date}.png")

class RawAndDefaultsHelpFormatter( # ty https://stackoverflow.com/questions/61324536/
    argparse.RawDescriptionHelpFormatter, argparse.ArgumentDefaultsHelpFormatter
):
    pass


def main():
    parser = argparse.ArgumentParser(
        "benchcat",
        description="""
▄ ▄▖▖ ▖▄▖▖▖▄▖▄▖▄▖
▙▘▙▖▛▖▌▌ ▙▌▌ ▌▌▐
▙▘▙▖▌▝▌▙▖▌▌▙▖▛▌▐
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
        default=100,
        help="Number of rows to generate in each batch"
    )
    args = parser.parse_args()

    batchsize, batches = args.numrows, args.batches
    # batchsize, batches = 100, 5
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
        dt_post, batchsize_kb, avg_rowsize_kb = postalerts(numalerts=batchsize)
        log_elapsed(
            dt_post,
            f"Posting (_tap_client.post) {batchsize} alerts ({batchsize_kb=:.3f} {avg_rowsize_kb=:.3f})"
        )
        count, dt_count = get_table_count(TABLE)
        log_elapsed(dt_count, "Count query")
        log.info(f"Table {TABLE} has {count} rows")

        for l, dat in zip(
            ['dt_posts', 'dt_counts', 'counts', 'batchsizes_kb', 'avg_rowsizes_kb'],
            [dt_post, dt_count, count, batchsize_kb, avg_rowsize_kb]
        ):
            benchdata[l].append(dat)

    with open(f"results/benchdata-{date}.json", "w") as file:
        json.dump(benchdata, file, indent=2)

    plot_bench_data(benchdata, date)
