
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>

#define N 100000000L
#define MB 512UL

// False sharing benchmark
double run_counters(int nt, int stride, long *total)
{
    size_t bytes =
        ((size_t)nt * stride * sizeof(long) + 63) / 64 * 64;

    long *cnt = aligned_alloc(64, bytes);

    if (cnt == NULL) {
        perror("Memory allocation failed");
        exit(EXIT_FAILURE);
    }

    memset(cnt, 0, bytes);

    omp_set_num_threads(nt);

    double t0 = omp_get_wtime();

    #pragma omp parallel num_threads(nt)
    {
        volatile long *p =
            &cnt[omp_get_thread_num() * stride];

        for (long i = 0; i < N / nt; i++) {
            (*p)++;
        }
    }

    double elapsed = omp_get_wtime() - t0;

    *total = 0;

    for (int i = 0; i < nt; i++) {
        *total += cnt[i * stride];
    }

    free(cnt);

    return elapsed;
}

// NUMA memory sweep benchmark
double run_sweep(char *buf, size_t n, int nt)
{
    long sum = 0;

    omp_set_num_threads(nt);

    double t0 = omp_get_wtime();

    for (int pass = 0; pass < 4; pass++) {

        #pragma omp parallel for reduction(+:sum)

        for (size_t i = 0; i < n; i += 64) {
            sum += buf[i];
        }
    }

    double elapsed = omp_get_wtime() - t0;

    if (sum == 0) {
        printf("Unexpected zero sum\n");
    }

    return elapsed;
}

int main(void)
{
    int tc[] = {1, 2, 4};

    // TABLE 1: FALSE SHARING
    printf("Table 1: False Sharing (%ld increments in total)\n", N);

    printf("Layout   | Threads | Final Count | Correctness | Time (s)\n");

    printf("---------------------------------------------------------\n");

    for (int i = 0; i < 3; i++) {

        for (int s = 1; s <= 8; s *= 8) {

            long total;

            double t = run_counters(tc[i], s, &total);

            printf("%-8s | %7d | %11ld | %-11s | %8.4f\n",
                   s == 1 ? "adjacent" : "padded",
                   tc[i],
                   total,
                   total == N ? "Correct" : "INCORRECT",
                   t);
        }

        printf("---------------------------------------------------------\n");
    }

    // TABLE 2: NUMA MEMORY SWEEP
    size_t n = MB << 20;

    char *buf = malloc(n);

    if (buf == NULL) {
        perror("Memory allocation failed");
        return EXIT_FAILURE;
    }

    memset(buf, 1, n);

    printf("\nTable 2: Memory Sweep of %lu MB (4 passes)\n", MB);

    printf("Threads | Time (s)\n");
    printf("-------------------\n");

    for (int i = 0; i < 2; i++) {

        double t = run_sweep(buf, n, tc[i]);

        printf("%7d | %8.4f\n", tc[i], t);
    }

    free(buf);

    return 0;
}
