"""Generate the synthetic Stage 2 teaching data (counts, GFF3, VCF).

Built from data/genes.tsv and data/samples.tsv. Synthetic and seeded:
for practice only, NOT real biological measurements.
Run: python3 tools/make_data_stage2.py
"""
import csv, os, random

random.seed(4040)
D = os.path.join(os.path.dirname(__file__), "..", "data")
genes = list(csv.DictReader(open(os.path.join(D, "genes.tsv")), delimiter="\t"))
samples = list(csv.DictReader(open(os.path.join(D, "samples.tsv")), delimiter="\t"))

# counts.tsv: gene x sample read counts; some genes respond to heat
with open(os.path.join(D, "counts.tsv"), "w") as fh:
    fh.write("gene_id\t" + "\t".join(s["sample_id"] for s in samples) + "\n")
    for g in genes:
        base = random.choice([0, 5, 20, 80, 300, 1200])
        fold = random.choice([1] * 8 + [4, 0.25])
        row = []
        for s in samples:
            mu = base * (fold if s["condition"] == "heat" else 1) * random.uniform(0.7, 1.3)
            row.append(str(int(round(mu))))
        fh.write(g["gene_id"] + "\t" + "\t".join(row) + "\n")

# genes.gff3: gene features, plus exon and CDS for protein_coding
with open(os.path.join(D, "genes.gff3"), "w") as fh:
    fh.write("##gff-version 3\n")
    for g in sorted(genes, key=lambda x: (x["chrom"], int(x["start"]))):
        s, e = int(g["start"]), int(g["end"])
        gid = g["gene_id"]
        fh.write(f"{g['chrom']}\tsynthetic\tgene\t{s}\t{e}\t.\t{g['strand']}\t.\tID={gid};biotype={g['biotype']}\n")
        if g["biotype"] == "protein_coding" and e - s > 300:
            n = random.randint(1, 4)
            cuts = sorted(random.sample(range(s + 1, e), 2 * n))
            for k in range(n):
                a, b = cuts[2 * k], cuts[2 * k + 1]
                fh.write(f"{g['chrom']}\tsynthetic\texon\t{a}\t{b}\t.\t{g['strand']}\t.\tID={gid}.exon{k + 1};Parent={gid}\n")
                if b - a > 30:
                    fh.write(f"{g['chrom']}\tsynthetic\tCDS\t{a + 10}\t{b - 10}\t.\t{g['strand']}\t0\tID={gid}.cds{k + 1};Parent={gid}\n")

# variants.vcf: 300 SNVs, about half inside genes
with open(os.path.join(D, "variants.vcf"), "w") as fh:
    fh.write("##fileformat=VCFv4.2\n##source=masfoofa-synthetic\n")
    for c in range(1, 6):
        fh.write(f"##contig=<ID=chr{c}>\n")
    fh.write('##INFO=<ID=DP,Number=1,Type=Integer,Description="Read depth">\n')
    fh.write("#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n")
    recs = []
    for i in range(300):
        if random.random() < 0.5:
            g = random.choice(genes)
            chrom, pos = g["chrom"], random.randint(int(g["start"]), int(g["end"]))
        else:
            chrom, pos = f"chr{random.randint(1, 5)}", random.randint(1_000, 31_000_000)
        ref = random.choice("ACGT")
        alt = random.choice([b for b in "ACGT" if b != ref])
        qual = round(random.uniform(5, 99), 1)
        filt = "PASS" if qual >= 20 else "LowQual"
        recs.append((chrom, pos, ref, alt, qual, filt, random.randint(4, 120)))
    for k, (chrom, pos, ref, alt, qual, filt, dp) in enumerate(sorted(recs)):
        fh.write(f"{chrom}\t{pos}\tvar{k + 1}\t{ref}\t{alt}\t{qual}\t{filt}\tDP={dp}\n")
print("done")
