import re
import matplotlib.pyplot as plt
import numpy as np

def parse_logs(filename):
    log_pattern = (
        r'(\d{4}-\d{2}-\d{2})\s(\d{2}:\d{2}:\d{2}).+Handling.'
        r'(\d+).+(?:\n.+){9}\n.+:\s(\d\.\d+)\n.+:\s(\d\.\d+)\n.+:\s(\d\.\d+)'
    )

    tstamps, parse_ts, wrangle_ts, store_ts = [], [], [] ,[]
    alertcount = 0
    with open(filename, 'r+') as f:
        text = f.read()
        match = re.findall(log_pattern, text)
        if match:
            # print("found", match.groups())
            # [print(m) for m in match]
            for m in match:
                d, t, a, pt, wt, st = m
                # print(d, t, a, pt, wt, st)
                tstamps.append((d,t))
                alertcount += int(a)
                parse_ts.append(float(pt))
                wrangle_ts.append(float(wt))
                store_ts.append(float(st))

    return parse_ts, wrangle_ts, store_ts

# parse_ts, wrangle_ts, store_ts = parse_logs('brokerpoll_counts_LASS.log')
# plt.plot(parse_ts, label='parse time')
# plt.plot(wrangle_ts, label='wrangle time')
# plt.plot(store_ts, label='store time')
# plt.xlabel("alert block (10 alerts each)")
# plt.ylabel("Time (s)")
# plt.legend()
# # plt.savefig('timseries.pdf')
# plt.show()

parse_ts, wrangle_ts, store_ts = parse_logs('logs/brokerpoll_counts_LASS.log')
laptop_means = [ # for alerts in batches of 10
    np.mean(parse_ts),
    np.mean(wrangle_ts),
    np.mean(store_ts)
]

parse_ts, wrangle_ts, store_ts = parse_logs('logs/prelimtests_brokerpoll_counts_LASS.log')
vm_means = [ # for alerts in batches of 10
    np.mean(parse_ts),
    np.mean(wrangle_ts),
    np.mean(store_ts)
]

vm_alertrate = 10/(2*sum(vm_means)) # alerts/s
vm_dailyrate = vm_alertrate * (60*60*24)  # alerts/day

laptop_alertrate = 10/(2*sum(laptop_means)) # alerts/s
laptop_dailyrate = laptop_alertrate * (60*60*24)
print(int(vm_alertrate), 'alerts/s on VM')
print(int(vm_dailyrate), "alerts/day on VM")
print(int(laptop_alertrate), "alerts/s on laptop")
print(int(laptop_dailyrate), "alerts/day on laptop")

fig, axs = plt.subplot_mosaic(
    """
    CBD
    ARD
    """,
    figsize=(16,9),
    layout='constrained'
)
fig.suptitle("Preliminary FASTDB Benchmarking Tests (Broker → Mongo Cache)")
axs['A'].bar(
    ['Parse Time', 'Wrangle Time', 'Store Time'],
    vm_means,
    label='Arbutus VM on HDD'
)
axs['A'].bar(
    ['Parse Time', 'Wrangle Time', 'Store Time'],
    laptop_means,
    label='Macbook Air M2, SSD drive, local test'
)
axs['A'].set_ylabel("Average Ingestion Time (s)")
axs['A'].legend()
axs['A'].set_title("Broker → Mongo cache")

axs['B'].bar(
    ['Laptop', 'VM'],
    [laptop_alertrate, vm_alertrate]
)
axs['B'].set_ylabel("Estimated alert rate (alerts/s)")
axs['B'].axhline(y=700, c='y', linestyle='-.', label='approx average rate')
axs['B'].axhline(y=1400, c='r', linestyle='-.', label='peak rate')
axs['B'].legend()

axs['R'].bar(
    ['Laptop', 'VM'],
    [laptop_dailyrate, vm_dailyrate]
)
axs['R'].set_ylabel("Estimated daily rate (alerts/24h)")
axs['R'].axhline(y=7000000, linestyle='-.', c='r', label='Expected Rubin Daily Rate')
axs['R'].legend()

axs['C'].plot(parse_ts, label='parse time')
axs['C'].plot(wrangle_ts, label='wrangle time')
axs['C'].plot(store_ts, label='store time', c='r')
axs['C'].set_yscale('log')
axs['C'].set_xlabel("alert batch (10 alerts each)")
axs['C'].set_ylabel("Time (s)")
axs['C'].set_title("Broker → Mongo cache")
axs['C'].legend()

axs['D'].hist(store_ts, bins=100, label='VM Store Time')
# axs['D'].hist(parse_ts, bins=150)
axs['D'].set_xlim(0, 0.1)
axs['D'].legend()
axs['D'].set_xlabel("Times (s)")
axs['D'].set_title("Time Distribution")

plt.show()
plt.close()

# if __name__ == "__main__":
#     pass
