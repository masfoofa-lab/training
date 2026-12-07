"""Generate the synthetic teaching dataset used in Stage 1.

The data imitate a small plant heat-stress RNA-seq experiment. They are
synthetic (random, seeded) and exist only to practise command-line skills.
They are NOT real biological measurements.
Run: python3 tools/make_data.py
"""
import gzip, os, random

random.seed(2026)
ROOT = os.path.join(os.path.dirname(__file__), "..", "data")
os.makedirs(os.path.join(ROOT, "reads"), exist_ok=True)

# samples.tsv: 12 samples
rows = ["sample_id\tcondition\ttissue\treplicate\treads_file"]
i = 0
for cond in ("control", "heat"):
    for tissue in ("leaf", "root"):
        for rep in (1, 2, 3):
            i += 1
            sid = f"S{i:02d}"
            rows.append(f"{sid}\t{cond}\t{tissue}\t{rep}\t{sid}.fastq.gz")
open(os.path.join(ROOT, "samples.tsv"), "w").write("\n".join(rows) + "\n")

# genes.tsv: 400 genes on 5 chromosomes
biotypes = ["protein_coding"] * 7 + ["lncRNA", "tRNA", "pseudogene"]
rows = ["gene_id\tchrom\tstart\tend\tstrand\tbiotype"]
for g in range(1, 401):
    chrom = f"chr{random.randint(1, 5)}"
    start = random.randint(1_000, 30_000_000)
    length = random.randint(80, 12_000)
    rows.append(f"GENE{g:04d}\t{chrom}\t{start}\t{start + length - 1}\t{random.choice('+-')}\t{random.choice(biotypes)}")
open(os.path.join(ROOT, "genes.tsv"), "w").write("\n".join(rows) + "\n")

# proteins.fasta: 60 proteins
aa = "ACDEFGHIKLMNPQRSTVWY"
names = ["kinase", "transporter", "heat shock protein", "transcription factor", "peroxidase", "unknown protein"]
out = []
for p in range(1, 61):
    seq = "M" + "".join(random.choice(aa) for _ in range(random.randint(80, 400)))
    out.append(f">PROT{p:03d} {random.choice(names)}")
    out += [seq[k:k + 60] for k in range(0, len(seq), 60)]
open(os.path.join(ROOT, "proteins.fasta"), "w").write("\n".join(out) + "\n")

# reads: one small gzipped FASTQ per sample
for s in range(1, 13):
    n = random.randint(150, 400)
    gc_bias = random.uniform(0.35, 0.55)
    lines = []
    for r in range(n):
        L = random.randint(50, 150)
        seq = "".join(random.choice("GC") if random.random() < gc_bias else random.choice("AT") for _ in range(L))
        qual = "".join(chr(33 + random.randint(20, 40)) for _ in range(L))
        lines += [f"@S{s:02d}_read{r + 1}", seq, "+", qual]
    with gzip.open(os.path.join(ROOT, "reads", f"S{s:02d}.fastq.gz"), "wt") as fh:
        fh.write("\n".join(lines) + "\n")
print("done")
