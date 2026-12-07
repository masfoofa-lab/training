"""Generate the synthetic Stage 4 teaching data.

- data/rnaseq/transcripts.fa : 60 synthetic transcripts (one per gene)
- data/rnaseq/pathways.tsv   : 8 synthetic pathways (term, gene)
- data/rnaseq/*.fastq.gz     : 6 RNA-seq samples (3 control, 3 heat)
- data/rnaseq2/*.fastq.gz    : 8 more samples for the Stage 4 project
- data/dna/ref.fa, reads.fastq.gz : a 20 kb genome and reads with planted SNVs

Reads are simulated, so the true answers are known; the truth is written
outside the repository (argument 1) and only checksummed in check.py.
Synthetic, seeded, for practice only. NOT real biological data.
Run: python3 tools/make_data_stage4.py TRUTH_DIR
"""
import gzip, json, math, os, random, sys

rng = random.Random(7070)
D = os.path.join(os.path.dirname(__file__), "..", "data")
truth_dir = sys.argv[1]
ADAPTER = "AGATCGGAAGAGCACACGTCTGAACTCCAGTCAC"
comp = str.maketrans("ACGT", "TGCA")


def rseq(n):
    return "".join(rng.choice("ACGT") for _ in range(n))


def revcomp(s):
    return s.translate(comp)[::-1]


genes = [f"HSG{g + 1:03d}" for g in range(60)]
tx = {g: rseq(rng.randint(700, 2400)) for g in genes}
with open(os.path.join(D, "rnaseq", "transcripts.fa"), "w") as fh:
    for g in genes:
        fh.write(f">{g}\n")
        s = tx[g]
        for i in range(0, len(s), 70):
            fh.write(s[i:i + 70] + "\n")

base = {g: math.exp(rng.gauss(4, 1.1)) for g in genes}


def make_design(up, down):
    fold = {g: 1.0 for g in genes}
    for g in up:
        fold[g] = 4.0
    for g in down:
        fold[g] = 0.25
    return fold


shuffled = genes[:]
rng.shuffle(shuffled)
up1, down1 = shuffled[:8], shuffled[8:14]
up2, down2 = shuffled[20:27], shuffled[27:33]

# pathways: heat_shock_response is enriched in up1
pathways = {"heat_shock_response": up1[:6] + shuffled[40:44]}
pool = [g for g in genes if g not in pathways["heat_shock_response"]]
for name in ["photosynthesis", "cell_wall", "ribosome", "lipid_metabolism", "dna_repair", "transport", "signalling"]:
    pathways[name] = rng.sample(pool, rng.randint(8, 11))
with open(os.path.join(D, "rnaseq", "pathways.tsv"), "w") as fh:
    fh.write("term\tgene\n")
    for t, gs in pathways.items():
        for g in sorted(gs):
            fh.write(f"{t}\t{g}\n")


def qual_string(n, bad_tail):
    q = [chr(33 + rng.randint(30, 40)) for _ in range(n)]
    if bad_tail:
        for i in range(n - bad_tail, n):
            q[i] = chr(33 + rng.randint(2, 8))
    return "".join(q)


def simulate(folder, samples, fold, nreads):
    true_tpm = {}
    for sid, cond in samples:
        expr = {g: base[g] * (fold[g] if cond == "heat" else 1.0) * math.exp(rng.gauss(0, 0.15)) for g in genes}
        weights = [expr[g] * len(tx[g]) for g in genes]
        tot = sum(expr[g] for g in genes)
        true_tpm[sid] = {g: 1e6 * expr[g] / tot for g in genes}
        with gzip.open(os.path.join(folder, f"{sid}.fastq.gz"), "wt") as fh:
            for r in range(nreads):
                g = rng.choices(genes, weights)[0]
                L = 75
                start = rng.randint(0, len(tx[g]) - L)
                frag = tx[g][start:start + L]
                if rng.random() < 0.5:
                    frag = revcomp(frag)
                frag = "".join(b if rng.random() > 0.005 else rng.choice("ACGT") for b in frag)
                bad = 0
                if rng.random() < 0.05:            # short insert: adapter read-through
                    keep = rng.randint(35, 60)
                    frag = (frag[:keep] + ADAPTER + rseq(L))[:L]
                if rng.random() < 0.08:            # low-quality tail
                    bad = rng.randint(10, 30)
                fh.write(f"@{sid}.{r + 1}\n{frag}\n+\n{qual_string(L, bad)}\n")
    return true_tpm


s1 = [("C1", "control"), ("C2", "control"), ("C3", "control"), ("H1", "heat"), ("H2", "heat"), ("H3", "heat")]
s2 = [(f"A{i}", "control") for i in range(1, 5)] + [(f"B{i}", "heat") for i in range(1, 5)]
tpm1 = simulate(os.path.join(D, "rnaseq"), s1, make_design(up1, down1), 15000)
simulate(os.path.join(D, "rnaseq2"), s2, make_design(up2, down2), 15000)
for folder, samples in ((os.path.join(D, "rnaseq"), s1), (os.path.join(D, "rnaseq2"), s2)):
    with open(os.path.join(folder, "samples.tsv"), "w") as fh:
        fh.write("sample_id\tcondition\tfastq\n")
        for sid, cond in samples:
            fh.write(f"{sid}\t{cond}\t{sid}.fastq.gz\n")

# DNA: 20 kb genome, 3000 reads, 10 homozygous SNVs
ref = rseq(20000)
with open(os.path.join(D, "dna", "ref.fa"), "w") as fh:
    fh.write(">chrS\n")
    for i in range(0, len(ref), 70):
        fh.write(ref[i:i + 70] + "\n")
positions = sorted(rng.sample(range(500, 19500), 10))
alt = list(ref)
snvs = []
for p in positions:
    a = rng.choice([b for b in "ACGT" if b != ref[p]])
    alt[p] = a
    snvs.append([p + 1, ref[p], a])
alt = "".join(alt)
with gzip.open(os.path.join(D, "dna", "reads.fastq.gz"), "wt") as fh:
    for r in range(3000):
        s = rng.randint(0, len(alt) - 100)
        frag = alt[s:s + 100]
        if rng.random() < 0.5:
            frag = revcomp(frag)
        frag = "".join(b if rng.random() > 0.002 else rng.choice("ACGT") for b in frag)
        fh.write(f"@dna.{r + 1}\n{frag}\n+\n{'I' * 100}\n")

os.makedirs(truth_dir, exist_ok=True)
json.dump({"tpm": tpm1, "up1": up1, "down1": down1, "up2": up2, "down2": down2,
           "snvs": snvs, "top_term": "heat_shock_response"},
          open(os.path.join(truth_dir, "stage4_truth.json"), "w"), indent=1)
print("done")
