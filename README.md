# Cache Coherence and NUMA Memory Access Performance Lab

> **Lab experiment:** Analyze MSI, MESI and MOESI cache-coherence protocols, investigate false sharing, and examine memory-access performance under NUMA policies.

This repository contains the experiment description, implementation files, recorded terminal results, comparison tables and plots. Measurements are transcribed from the Ubuntu VMware terminal session; they are **single-run observations**, not statistically averaged benchmark results.

## 1. Problem Statement

In a multicore system, each processor core may keep a copy of memory data in its private cache. When multiple cores read and write shared cache lines, the hardware must maintain a consistent view of memory. Cache-coherence protocols coordinate these copies, but repeated writes to a cache line can create invalidations and bus traffic.

A related performance issue is **false sharing**: threads update different variables, but those variables reside on the same cache line. Although the variables are logically independent, cache coherence operates at cache-line granularity, so the line can repeatedly move between cores.

NUMA (Non-Uniform Memory Access) systems have multiple memory nodes. Access latency can depend on whether a CPU accesses memory attached to its local node or another node. This experiment also checks whether the virtual machine exposes more than one NUMA node before attempting a remote-memory comparison.

## 2. Objectives

1. Simulate the state transitions and coherence activity of MSI, MESI and MOESI.
2. Compare adjacent and cache-line-padded per-thread counters to demonstrate false sharing.
3. inspect the NUMA topology visible to the Ubuntu virtual machine.
4. Measure a memory-sweep workload with different thread counts and a node-0 memory policy.
5. Compare the recorded observations and identify the limitations of testing NUMA behavior inside a VM.

## 3. Experiment Overview and Architecture

The experiment has four components:

| Component | Program | Purpose | Main output |
|---|---|---|---|
| A | `coherence_sim.py` | Teaching simulation of MSI, MESI and MOESI with adjacent/padded layouts | Bus transactions, invalidations, writebacks, cache-to-cache transfers and state traces |
| B | `false_sharing.c` | Two-thread counter benchmark | Final count and elapsed time for adjacent and padded layouts |
| C | `numa_sweep.c` | Memory sweep with configurable thread count and optional NUMA binding through `numactl` | Checksum and elapsed time |
| D | `compare_numa.c` | Combined false-sharing and memory-sweep benchmark | Tables comparing layouts, thread counts and memory-sweep times |

### Processing flow

```mermaid
flowchart TD
    A[Experiment configuration] --> B[Cache-coherence simulator]
    A --> C[False-sharing benchmark]
    A --> D[NUMA topology inspection]
    D --> E[NUMA memory-sweep benchmark]
    C --> F[Integrated comparison benchmark]
    E --> F
    B --> G[Protocol counters and state traces]
    C --> H[Elapsed-time observations]
    E --> H
    F --> H
    G --> I[Result tables and plots]
    H --> I
    I --> J[Performance analysis and conclusion]
```

### Key concepts

- **MSI:** Modified, Shared and Invalid states.
- **MESI:** Adds the Exclusive state. A core holding a line exclusively can transition from E to M on a write without first issuing an upgrade transaction in this simulator.
- **MOESI:** Adds the Owned state, allowing a dirty line to be shared while one cache retains responsibility for the modified data.
- **False sharing:** Independent variables share a cache line and writes by one core can invalidate another core's copy.
- **Padding:** The benchmark uses a stride of eight `long` elements for the padded case. On the tested 64-bit Linux environment this is intended to separate counters by 64 bytes; it assumes a 64-byte cache line.
- **NUMA first-touch:** Physical page placement is commonly influenced by the CPU/node that first writes the page. The supplied programs initialize buffers with `memset`, so the initialization and memory policy must be considered when interpreting results.

## 4. Hardware and Software Configuration

The following values were visible in the terminal output. Items not recorded are intentionally left unspecified. To capture exact OS, kernel, compiler and utility versions on your VM before committing, run `./scripts/capture_environment.sh`; it writes `results/environment.txt`.

| Setting | Observed configuration |
|---|---|
| Environment | Ubuntu running in VMware (guest VM) |
| CPU model string | Intel(R) Core(TM) Ultra 7 255H |
| Guest CPU topology | 4 CPUs listed as `0-3`; `lscpu` reported 4 sockets, 1 core per socket and 1 thread per core |
| NUMA nodes exposed to guest | **1 node (node 0)** |
| Node 0 memory | 4865 MB total; 560 MB free at the time of inspection |
| Compiler | GCC with OpenMP support (`gcc -fopenmp`); exact version not recorded |
| Python | Python 3; exact version not recorded |
| NUMA utility | `numactl` |
| Simulator run | `python3 coherence_sim.py 1000` |
| Counter benchmark | `OMP_NUM_THREADS=2` |
| Memory sweep | 512 MB buffer, 4 passes |

> **Virtualization note:** `lscpu` reports the topology exposed by the guest. The four virtual socket entries should not be interpreted as four physical sockets in the host processor.

## 5. Repository Structure

```text
cache-coherence-numa-lab/
├── README.md
├── .gitignore
├── src/
│   ├── coherence_sim.py
│   ├── false_sharing.c
│   ├── numa_sweep.c
│   └── compare_numa.c
├── results/
│   ├── simulator_results.csv
│   ├── false_sharing_direct.csv
│   ├── integrated_false_sharing.csv
│   ├── integrated_memory_sweep.csv
│   └── numa_sweep.csv
├── plots/
│   ├── simulator_transactions.svg
│   ├── false_sharing_direct.svg
│   ├── integrated_false_sharing.svg
│   ├── integrated_memory_sweep.svg
│   └── numa_sweep_observations.svg
└── scripts/
    ├── import_local_sources.sh
    └── generate_plots.py
```

The C and Python source files are the programs executed for the experiment. Copy the source files you already created into `src/` using `scripts/import_local_sources.sh` (instructions below). Compiled binaries are not committed.

## 6. Experimental Procedure

Run commands from the repository root after the source files have been copied into `src/`.

### 6.1 Inspect the environment

```bash
numactl --hardware
lscpu | grep -E 'Socket|Core|Thread|NUMA'
```

The VM exposed only node 0. Consequently, a remote-node command targeting node 1 is not valid in this environment.

### 6.2 Run the coherence simulator

```bash
python3 src/coherence_sim.py 1000
```

The simulator prints a short state trace and protocol counters for adjacent and padded layouts. These are **simulated protocol events**, not hardware performance-counter measurements.

### 6.3 Build and run the false-sharing benchmark

```bash
gcc -O2 src/false_sharing.c -fopenmp -o build/false_sharing
OMP_NUM_THREADS=2 ./build/false_sharing adjacent
OMP_NUM_THREADS=2 ./build/false_sharing padded
```

Both layouts should report a total of 100,000,000 increments. Compare elapsed time, not just the final count.

### 6.4 Build and run the NUMA memory sweep

```bash
gcc -O2 src/numa_sweep.c -fopenmp -o build/numa_sweep
OMP_NUM_THREADS=2 ./build/numa_sweep 512
OMP_NUM_THREADS=1 ./build/numa_sweep 512
```

The node-0-bound run used in this experiment was:

```bash
OMP_NUM_THREADS=2 numactl --cpunodebind=0 --membind=0 ./build/numa_sweep 512
```

Do **not** run `--membind=1` unless `numactl --hardware` shows that node 1 exists and is available.

### 6.5 Build and run the integrated benchmark

```bash
gcc -O2 src/compare_numa.c -fopenmp -o build/compare_numa
./build/compare_numa
```

The program reports adjacent/padded counter timings for 1, 2 and 4 threads, followed by a 512 MB memory sweep using 1 and 2 threads.

## 7. Recorded Results

All values below are copied from the terminal output supplied for this run. Times are in seconds.

### 7.1 Cache-coherence simulator (1,000 iterations)

| Layout | Protocol | Bus transactions | BusRd | BusRdX | BusUpgr | Invalidations | Writebacks | C2C transfers | Silent E→M |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Adjacent | MSI | 4000 | 2000 | 0 | 2000 | 1999 | 1999 | 0 | 0 |
| Adjacent | MESI | 3999 | 2000 | 0 | 1999 | 1999 | 1999 | 0 | 1 |
| Adjacent | MOESI | 3999 | 2000 | 0 | 1999 | 1999 | 0 | 1999 | 1 |
| Padded | MSI | 4 | 2 | 0 | 2 | 0 | 0 | 0 | 0 |
| Padded | MESI | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 2 |
| Padded | MOESI | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 2 |

**Observation:** In this simulator, the adjacent layout repeatedly causes coherence activity because both cores contend for one modeled cache line. The padded layout keeps the counters on separate modeled cache lines, so the recorded traffic is much lower. MOESI records cache-to-cache transfers in this model rather than writebacks for the adjacent case. The exact counts depend on the simulator's implementation and assumptions.

### 7.2 Direct false-sharing benchmark (2 threads)

| Layout | Threads | Final count | Time (s) |
|---|---:|---:|---:|
| Adjacent | 2 | 100,000,000 | 0.0987 |
| Padded | 2 | 100,000,000 | 0.0154 |

The padded run was approximately **6.41× faster** in this particular run (about **84.4% lower elapsed time**). Both runs produced the expected total count.

![Direct false-sharing benchmark](plots/false_sharing_direct.svg)

### 7.3 Integrated false-sharing benchmark

| Layout | Threads | Final count | Correctness | Time (s) |
|---|---:|---:|---|---:|
| Adjacent | 1 | 100,000,000 | Correct | 0.0708 |
| Padded | 1 | 100,000,000 | Correct | 0.0680 |
| Adjacent | 2 | 100,000,000 | Correct | 0.0846 |
| Padded | 2 | 100,000,000 | Correct | 0.0353 |
| Adjacent | 4 | 100,000,000 | Correct | 0.0614 |
| Padded | 4 | 100,000,000 | Correct | 0.0263 |

![Integrated false-sharing comparison](plots/integrated_false_sharing.svg)

**Observation:** The one-thread timings are close, as there is no inter-thread cache-line ping-pong. With two and four threads, the padded version is faster in the recorded run. The observed adjacent-to-padded time ratios are about 2.40× for two threads and 2.33× for four threads.

### 7.4 Integrated memory sweep (512 MB, 4 passes)

| Threads | Time (s) |
|---:|---:|
| 1 | 0.1842 |
| 2 | 0.1186 |

![Integrated memory-sweep comparison](plots/integrated_memory_sweep.svg)

**Observation:** The two-thread run completed in less time in this sample. A single timing pair is not enough to claim a general scaling result; VM scheduling, CPU allocation, memory bandwidth and background activity can affect the result.

### 7.5 Standalone NUMA memory sweep

| Run configuration | Threads | Buffer | Sum | Time (s) |
|---|---:|---:|---:|---:|
| Normal execution | 2 | 512 MB | 33,554,432 | 0.2424 |
| Normal execution | 1 | 512 MB | 33,554,432 | 0.1998 |
| CPU node 0 + memory node 0 binding | 2 | 512 MB | 33,554,432 | 0.1436 |

![Standalone NUMA sweep observations](plots/numa_sweep_observations.svg)

The checksum is consistent across all three runs. The node-0-bound run was faster than the unbound two-thread run in this sample, but this does **not** demonstrate a local-versus-remote NUMA difference: only one NUMA node was available.

## 8. Performance Analysis

### 8.1 Why padding helps

The benchmark updates different per-thread counters, so the program does not require the threads to modify the same logical variable. However, when adjacent counters occupy the same cache line, a write by one core can invalidate another core's copy of that line. The line then has to be obtained again as ownership moves between cores. Padding separates the counters and reduces this false-sharing traffic.

### 8.2 Protocol comparison

The simulator illustrates the additional states provided by MESI and MOESI. MESI can avoid a separate upgrade transaction when a line is exclusively held. MOESI's Owned state models a way to share modified data without immediately writing it back to main memory. These are simulator counters and should not be presented as measured hardware bus transactions.

### 8.3 NUMA limitation

The VM reported `available: 1 nodes (0)`. Therefore:

- Node 0 CPU/memory binding was valid and completed.
- Node 1 memory binding failed because node 1 does not exist in the guest topology.
- A true remote-node latency comparison could not be performed in this VM.

A valid remote NUMA experiment requires a machine or virtual machine configuration that exposes at least two NUMA nodes. For rigorous first-touch testing, allocate and initialize memory under the intended memory policy, pin the worker threads appropriately, repeat runs, and compare medians.

### 8.4 Measurement limitations

- The results shown are individual observed runs, not medians from repeated trials.
- The VM may schedule virtual CPUs differently between runs.
- The memory-sweep program samples one byte every 64 bytes; it is a cache-line-stride workload, not a full sequential memory-bandwidth benchmark.
- The buffers are initialized using `memset`; first-touch placement and the thread performing initialization affect NUMA page placement.
- The simulator is a simplified teaching model and does not model every detail of a commercial CPU's coherence implementation.

## 9. Conclusion

The experiment demonstrated that cache-line placement can have a substantial effect on multithreaded performance. In the direct two-thread benchmark, padding reduced the recorded time from 0.0987 s to 0.0154 s while preserving the correct final count. The integrated benchmark showed the same direction of improvement for two and four threads. The simulator also showed much lower coherence activity for padded counters than for adjacent counters.

The NUMA tools and memory-sweep program executed successfully for the node exposed by the VM. However, because the guest exposed only one NUMA node, the experiment could not establish a remote-memory penalty. A multi-node system is required to complete that part of the comparison.

## 10. Future Improvements

- Repeat each benchmark at least five times and report the median and spread.
- Test on a host or VM exposing at least two NUMA nodes.
- Perform allocation and first-touch initialization under the selected NUMA memory policy.
- Record exact Ubuntu, GCC, Python, kernel and `numactl` versions.
- Add larger thread counts and multiple buffer sizes where the VM resources permit.
- If hardware performance counters are available, collect cache misses and coherence-related events and document the exact counter definitions.

## 11. Author / Academic Use

This repository documents a systems-lab experiment conducted in an Ubuntu VMware environment. Update this section with your course, semester, team members (if applicable), and faculty/lab details before submission.
