#!/usr/bin/env python3
"""Masfoofa Lab automatic checker.

Usage:
    python3 check.py            # check every exercise
    python3 check.py 1.5        # check one lesson (1.5a and 1.5b)
    python3 check.py 1          # check a whole stage
    python3 check.py --ci       # skip checks that only make sense on your own laptop

Your answers live in the answers/ folder. Each answer script runs in a
temporary copy of the repository, so nothing you do can damage the data.
Only the Python standard library is used.
"""
import gzip, hashlib, json, math, os, platform, random, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
ANS = os.path.join(ROOT, "answers")
SALT = "masfoofa-v1:"
TIMEOUT = 60

EXPECTED = {
    "1.1": "8aa922929891bacd948dee3d254591cf1cd762d67398d3d319fb56f02519cafb",
    "1.3a": "76cfaf1bb8e62e89b267003550109d61267c85488832b9ce9464b32978dd1d92",
    "1.3b": "735ac60c755c429a67b8f8ae9231f3700cb7083d5741404035712144ece14191",
    "1.4a": "877972ce1c313db7eb624b5b1a9045b51fc2055c6b4eb094501f1903191939b3",
    "1.4b": "304605f9835c0cf50091f557b45c0ba2563b7d6c8b71952d5d0a61c3f5423831",
    "1.5a": "80465aef3bbc8fcb4b5462fe0987792cf5a0be928d47a2a136165804d43b55ec",
    "1.5b": "f8d0fc86d49a009d87fdc17553e7a79c546baa839982ce27b41ebf4ba70a20fa",
    "1.6": "0ec2ffa1705b6c8639c94ef69380804da42785fb9b1c4310c9518cf1f439ac2b",
    "1.7": "2c128cf37953a3b05f472ebfeec452e73e5794b8ab100f331116c6df4b4f2039",
    "1.9": "2a22de0da8f5c7908363b246cdcc61c543de63e9fe85f34f23001358b9cc0299",
    "2.3": "9ba2fcfdc4f9aad414965915dcef537c0632adfe0aff29c0eaa1a0e7c45c1bed",
    "2.4a": "5a5a6aa53a9cba65969263979d3cb52c614d9b0ce21e0567ad1ae4a51150111f",
    "2.4b": "389c900197ade74de47f7750ffe1a38b0eb87e53bf5a3cfdd2f91c770ad68a69",
    "2.6": "909d92858750d23eb67a28065da3f1e0da7e230a06af1b799bbfe2ab8ceed34d",
    "2.7": "168e7c9c4a566a94b60f5daa25399474a06a8140343dd32c490f0e81c811dd84",
    "3.1": "34e9a530820b10097d3d168b8200a0b60074f7f827422d41b2ce404a06039864",
    "3.2": "0fae3b63579b6874902c61b0ed24a46d9e788d7f937b3fe9634fb16622a258e2",
    "3.3": "1cecf3d836dee3fdd33d7e2471050e87598ead1db052f158f865fbc3bd8e0468",
    "3.5": "bd8eaa77360ee46782632a45c62f07ae43117ec482b5b04c502ab5e84d349ffd",
    "4.1": "0894f5789cff402bf6bc5948be5613bd6966f26284e22610c2572a2e71c74bee",
    "5.1": "b60accd8a4a7c988a590db0a8bfdccfa79f9e309000b6a6824b5d99c798b737e",
    "5.2": "1ddcd6ed818f0a9a192aba968c7745ccdfb510a598d5ba213eaac9f57f0082eb",
    "5.4": "1dc7327d1bc21e878826619b7a9e3214a02fd347fd42f19ccd2f6049a8be15f8",
    "4.7": "580c2abacbc7bb9c4f778a1857a2a043f165bedcbd8062aa079ea3bb4c64cabc",
}

# Stage 4 answers come from simulated data, so the true values are known.
# They are packed here so the checker can compare your results with them.
TRUTH4 = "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"


def truth4():
    import zlib, base64
    return json.loads(zlib.decompress(base64.b64decode(TRUTH4)))


def xvg(path):
    if not os.path.exists(path):
        return []
    vals = []
    for l in open(path):
        if l.startswith(("#", "@")) or not l.strip():
            continue
        vals.append(float(l.split()[1]))
    return vals


def rmsf_ok(path):
    rows = read_tsv(path)
    if len(rows) != 129 or not {"resid", "rmsf_A"} <= set(rows[0]):
        return False, "يجب أن يحتوي الجدول 129 سطراً بالعمودين resid و rmsf_A."
    v = [float(r["rmsf_A"]) for r in rows]
    if min(v) <= 0 or max(v) > 10:
        return False, "قيم RMSF خارج المدى المعقول (0 إلى 10 Å)."
    return True, ""


def read_tsv(path):
    lines = [l.rstrip("\n").split("\t") for l in open(path) if l.strip()]
    return [dict(zip(lines[0], row)) for row in lines[1:]]


def de_score(path, up, down):
    rows = read_tsv(path)
    if not rows or not {"gene_id", "log2FoldChange", "padj"} <= set(rows[0]):
        return None, "الأعمدة المطلوبة: gene_id و log2FoldChange و padj."
    sig = {}
    for r in rows:
        try:
            if float(r["padj"]) < 0.05:
                sig[r["gene_id"]] = float(r["log2FoldChange"])
        except ValueError:
            pass
    hits = sum(1 for g in up if sig.get(g, 0) > 0) + sum(1 for g in down if sig.get(g, 0) < 0)
    fp = sum(1 for g in sig if g not in up + down)
    return (hits, len(up) + len(down), fp), ""

PNG_OUT = {"2.5": "results/2.5_lengths.png", "3.4": "results/3.4_libsize.png"}

# id: (answer file, kind, hint in Arabic, local_only)
EXERCISES = {
    "0.1": ("0.1.txt", "os", "اكتب في الملف ناتج الأمر uname -s كما يظهر لك.", True),
    "0.2": (None, "env", "فعّل البيئة بالأمر conda activate masfoofa ثم أعد الفحص.", True),
    "0.4": ("0.4.txt", "git", "اكتب اسمك في الملف ثم نفّذ git add و git commit.", True),
    "1.1": ("1.1.sh", "output", "تأكد أنك تعرض محتويات data/reads فقط.", False),
    "1.2": ("1.2.sh", "structure", "راجع أسماء المجلدات الثلاثة، ونسخ الملفات، وصلاحية التنفيذ على run.sh.", False),
    "1.3a": ("1.3a.sh", "output", "لا تعدّ سطر العناوين (header).", False),
    "1.3b": ("1.3b.sh", "output", "كل قراءة في FASTQ تشغل 4 أسطر، والملف مضغوط.", False),
    "1.4a": ("1.4a.sh", "output", "ابحث في أسطر العناوين التي تبدأ بـ > فقط.", False),
    "1.4b": ("1.4b.sh", "output", "استبعد أسطر العناوين أولاً، ثم استعمل grep -E.", False),
    "1.5a": ("1.5a.sh", "output", "عمود الكروموسوم هو العمود الثاني، ولا تنسَ sort قبل uniq -c.", False),
    "1.5b": ("1.5b.sh", "output", "الطول = end - start + 1، واطبع النتيجة بمنزلة عشرية واحدة.", False),
    "1.6": ("1.6.sh", "output", "رتّب رقمياً تنازلياً حسب الطول، ثم خذ أول 5.", False),
    "1.7": ("1.7.sh", "output", "اطبع اسم الملف فقط (basename) ثم عدد القراءات.", False),
    "1.8": ("gc.sh", "gc_script", "يجب أن يقرأ السكربت اسم الملف من $1 ويطبع رقماً واحداً بمنزلتين عشريتين.", False),
    "1.9": ("1.9.txt", "text", "اكتب الإجابات الأربع بالترتيب مفصولة بفواصل، مثل: a,b,c,d", False),
    "cp1": ("fastq_summary.sh", "summary_script", "راجع ترتيب الأعمدة، وسطر العناوين، وعدد المنازل العشرية.", False),
    "2.1": ("seqtools.py", "pyfunc", "جرّب دالتيك على تسلسلات قصيرة بنفسك، وانتبه للحروف الصغيرة وللحرف N.", False),
    "2.2": ("2.2.py", "fasta_script", "اقرأ اسم الملف من sys.argv[1]، وتذكّر أن التسلسل قد يمتد على عدة أسطر.", False),
    "2.3": ("2.3.py", "output", "استخدم gzip.open بالوضع \"rt\"، وسطر التسلسل هو الثاني من كل 4 أسطر.", False),
    "2.4a": ("2.4a.py", "output", "اجمع كل عمود (عينة) ثم رتّب تنازلياً.", False),
    "2.4b": ("2.4b.py", "output", "اجمع العدّ لكل جين عبر العينات، ثم اربطه بجدول الجينات، ثم groupby.", False),
    "2.5": ("2.5.py", "png_script", "تأكد أن السكربت يحفظ الصورة في results/2.5_lengths.png وينشئ المجلد إن لم يوجد.", False),
    "2.6": ("2.6.py", "output", "استخدم SeqIO.parse ورتّب حسب len(record.seq) تنازلياً.", False),
    "2.7": ("2.7.ipynb", "notebook", "شغّل كل الخلايا من البداية (Restart & Run All) واحفظ الدفتر.", False),
    "cp2": ("variants_by_feature.py", "cp2", "راجع: المتغيرات PASS فقط، وكل متغير يُعدّ مرة واحدة لكل نوع، وترتيب per_gene.", False),
    "3.1": ("3.1.R", "output", "الطول = end - start + 1، واطبع الوسيط بـ sprintf(\"%.1f\\n\", ...).", False),
    "3.2": ("3.2.R", "output", "filter ثم mutate ثم group_by ثم summarise ثم arrange(desc(n), chrom)، واطبع بـ cat(format_tsv(...)).", False),
    "3.3": ("3.3.R", "output", "حوّل الجدول إلى الشكل الطويل بـ pivot_longer، ثم left_join مع العينات.", False),
    "3.4": ("3.4.R", "png_script", "احفظ الشكل بـ ggsave في results/3.4_libsize.png، وأنشئ المجلد أولاً.", False),
    "3.5": ("3.5.R", "output", "احسب CPM لكل عمود، ثم عدّ الجينات التي CPM >= 50 في 6 عينات على الأقل.", False),
    "3.6": ("3.6.qmd", "quarto", "يحتاج الملف عنواناً (title) و3 كتل كود R على الأقل، ثم شغّل quarto render.", True),
    "4.1": ("4.1.txt", "text", "راجع الفرق بين GSE و GSM و SRR، وأدوات تنزيل SRA.", False),
    "4.2": ("stage4/fastp_summary.tsv", "fastp", "يجب أن يحتوي الملف 6 عينات بأعمدة sample و reads_before و reads_after، من ملفات fastp JSON.", False),
    "4.3": ("stage4/quant", "quant", "يجب أن يوجد answers/stage4/quant/SAMPLE.quant.sf لكل عينة من العينات الست.", False),
    "4.4": ("stage4/deseq2_results.tsv", "deseq", "تأكد أن المستوى المرجعي هو control، وأن المقارنة heat مقابل control.", False),
    "4.5": ("stage4/enrichment.tsv", "enrich", "استخدم الجينات المرتفعة (padj < 0.05 و log2FoldChange > 0) وكل جينات التحليل كخلفية (universe).", False),
    "4.6": ("stage4/calls.vcf", "vcf_calls", "تأكد من فهرسة المرجع، وترتيب BAM وفهرسته، ثم bcftools mpileup | bcftools call -mv.", False),
    "4.7": ("4.7.txt", "text", "راجع ما تقدّمه كل منصة: Xena و cBioPortal و recount3.", False),
    "cp4": ("stage4/cp4/deseq2_results.tsv", "cp4", "شغّل خطّك كاملاً على data/rnaseq2 واحفظ النتائج في answers/stage4/cp4/.", False),
    "5.1": ("5.1.py", "output", "عدّ الأحماض الأمينية القياسية فقط (is_aa)، وجزيئات الماء اسمها HOH.", False),
    "5.2": ("5.2.py", "output", "قيمة pLDDT مخزنة في عمود B-factor. استخدم ذرة CA لكل حمض أميني.", False),
    "5.3": ("stage5/5.3_lysozyme.png", "png_file", "احفظ الصورة من ChimeraX بالأمر save بعرض 1200 بكسل على الأقل.", False),
    "5.4": ("5.4.py", "output", "ابحث حول كل ذرات Trp62 بنصف قطر 5 Å، واستبعد الحمض نفسه، ورتّب حسب الرقم.", False),
    "5.5": ("stage5/docked.pdbqt", "docking", "راجع مركز الصندوق وحجمه حول موقع البنزين في البلورة.", False),
    "5.6": ("stage5/md/em_potential.xvg", "em", "يجب أن تنخفض الطاقة الكامنة وتنتهي بقيمة سالبة كبيرة. راجع خطوات البناء.", False),
    "5.7": ("stage5/md", "equil", "راجع ملفات nvt_temperature.xvg و npt_density.xvg و rmsd.xvg.", False),
    "5.8": ("stage5/rmsf.tsv", "rmsf", "يجب أن يحتوي الجدول 129 سطراً (حمضاً أمينياً) بالأعمدة resid و resname و rmsf_A.", False),
    "cp5": ("stage5/cp5", "cp5", "راجع قائمة الملفات المطلوبة في مشروع المرحلة 5.", False),
    "cap": ("capstone", "capstone", "راجع قائمة الملفات والأقسام المطلوبة في stage6/capstone.md.", False),
    "cp3": ("cp3_report.R", "cp3", "راجع: log2(CPM+1)، وأكثر 200 جين تبايناً، و prcomp(center=TRUE, scale.=FALSE).", False),
}


def norm(text):
    lines = [" ".join(line.split()) for line in text.strip().splitlines()]
    return "\n".join(line for line in lines if line)


def digest(ex, text):
    return hashlib.sha256((SALT + ex + ":" + norm(text)).encode()).hexdigest()


def sandbox():
    tmp = tempfile.mkdtemp(prefix="masfoofa-")
    shutil.copytree(os.path.join(ROOT, "data"), os.path.join(tmp, "data"))
    shutil.copytree(ANS, os.path.join(tmp, "answers"))
    return tmp


def interp(fname):
    if fname.endswith(".py"):
        return [sys.executable]
    if fname.endswith(".R"):
        return ["Rscript"]
    return ["bash"]


def png_size(path):
    with open(path, "rb") as fh:
        head = fh.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def fake_gff_vcf(box, rng):
    gff, vcf = os.path.join(box, "t.gff3"), os.path.join(box, "t.vcf")
    feats = []
    with open(gff, "w") as fh:
        fh.write("##gff-version 3\n")
        for g in range(rng.randint(5, 12)):
            s = rng.randint(1, 4000)
            e = s + rng.randint(200, 900)
            gid = f"G{g + 1:02d}"
            fh.write(f"chr1\tt\tgene\t{s}\t{e}\t.\t+\t.\tID={gid}\n")
            feats.append(("gene", s, e, gid))
            a = s + rng.randint(0, 100)
            b = a + rng.randint(50, 150)
            fh.write(f"chr1\tt\texon\t{a}\t{b}\t.\t+\t.\tID={gid}.e1;Parent={gid}\n")
            feats.append(("exon", a, b, gid))
            fh.write(f"chr1\tt\tCDS\t{a + 10}\t{b - 10}\t.\t+\t0\tID={gid}.c1;Parent={gid}\n")
            feats.append(("CDS", a + 10, b - 10, gid))
    by_type = {"gene": 0, "exon": 0, "CDS": 0, "intergenic": 0}
    per_gene = {}
    with open(vcf, "w") as fh:
        fh.write("##fileformat=VCFv4.2\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n")
        for i, pos in enumerate(sorted(rng.sample(range(1, 5500), rng.randint(40, 90)))):
            q = round(rng.uniform(5, 99), 1)
            filt = "PASS" if q >= 20 else "LowQual"
            fh.write(f"chr1\t{pos}\tv{i}\tA\tG\t{q}\t{filt}\tDP=30\n")
            if filt != "PASS":
                continue
            types = {t for t, s, e, _ in feats if s <= pos <= e}
            for t in types:
                by_type[t] += 1
            if "gene" not in types:
                by_type["intergenic"] += 1
            for t, s, e, g in feats:
                if t == "gene" and s <= pos <= e:
                    per_gene[g] = per_gene.get(g, 0) + 1
    return gff, vcf, by_type, per_gene


def run(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT)


def fake_fastq(path, rng):
    seqs = []
    with gzip.open(path, "wt") as fh:
        for i in range(rng.randint(30, 120)):
            L = rng.randint(40, 160)
            s = "".join(rng.choice("ACGT") for _ in range(L))
            seqs.append(s)
            fh.write(f"@r{i}\n{s}\n+\n{'I' * L}\n")
    total = sum(len(s) for s in seqs)
    gc = sum(s.count("G") + s.count("C") for s in seqs)
    return len(seqs), total / len(seqs), 100 * gc / total


def check(ex):
    fname, kind, hint, _ = EXERCISES[ex]
    path = os.path.join(ANS, fname) if fname else None
    if path and not os.path.exists(path):
        return "todo", ""
    try:
        if kind == "os":
            ok = open(path).read().strip() in ("Linux", "Darwin")
            return ("pass" if ok else "fail"), ""
        if kind == "env":
            if shutil.which("seqkit") is None:
                return "fail", "لم يُعثر على seqkit."
            if sys.version_info < (3, 9):
                return "fail", "نسخة بايثون أقدم من 3.9."
            return "pass", ""
        if kind == "git":
            name = run(["git", "config", "user.name"], ROOT).stdout.strip()
            log = run(["git", "log", "--format=%an", "--", "answers/0.4.txt"], ROOT).stdout.strip()
            text = open(path).read().strip()
            if not name:
                return "fail", "لم تضبط git config user.name بعد."
            if not log:
                return "fail", "الملف موجود لكنه لم يُحفظ في commit بعد."
            return ("pass" if text else "fail"), ""
        if kind == "png_file":
            size = png_size(path)
            if not size or size[0] < 800 or size[1] < 500:
                return "fail", "الملف ليس صورة PNG أو أن دقتها أقل من 800×500."
            return "pass", ""
        if kind == "docking":
            pdb = os.path.join(ROOT, "data", "structure", "181L.pdb")
            cry = [tuple(float(l[30 + 8 * i:38 + 8 * i]) for i in range(3))
                   for l in open(pdb) if l.startswith("HETATM") and l[17:20] == "BNZ"]
            pose = []
            for l in open(path):
                if l.startswith("ENDMDL"):
                    break
                if l.startswith(("ATOM", "HETATM")) and l[77:79].strip() not in ("H", "HD"):
                    pose.append(tuple(float(l[30 + 8 * i:38 + 8 * i]) for i in range(3)))
            if len(pose) != 6:
                return "fail", f"الوضعية الأولى فيها {len(pose)} ذرات ثقيلة، والبنزين فيه 6."
            d = [min(math.dist(p, c) for c in cry) for p in pose]
            rmsd = math.sqrt(sum(x * x for x in d) / len(d))
            if rmsd > 2.0:
                return "fail", f"أفضل وضعية تبعد {rmsd:.2f} Å عن البلورة. المطلوب 2 Å أو أقل."
            return "pass", ""
        if kind == "em":
            vals = xvg(path)
            if len(vals) < 10 or vals[-1] >= vals[0] or vals[-1] > -1e5:
                return "fail", ""
            return "pass", ""
        if kind == "equil":
            t = xvg(os.path.join(path, "nvt_temperature.xvg"))
            d = xvg(os.path.join(path, "npt_density.xvg"))
            r = xvg(os.path.join(path, "rmsd.xvg"))
            if not t or abs(sum(t) / len(t) - 300) > 5:
                return "fail", "متوسط درجة الحرارة في NVT ليس قريباً من 300 K."
            if not d or not 980 <= sum(d) / len(d) <= 1030:
                return "fail", "متوسط الكثافة في NPT ليس قريباً من كثافة الماء."
            if len(r) < 50 or max(r) > 0.6:
                return "fail", "ملف RMSD قصير (أقل من 50 نقطة) أو أن القيم كبيرة جداً (> 0.6 nm)."
            return "pass", ""
        if kind == "rmsf":
            ok, msg = rmsf_ok(path)
            return ("pass" if ok else "fail"), msg
        if kind == "cp5":
            if not os.path.exists(os.path.join(ANS, "cp5_run.sh")):
                return "fail", "السكربت answers/cp5_run.sh غير موجود."
            need = ["mutant.pdb", "rmsd_wt.xvg", "rmsd_mut.xvg", "rmsf_wt.tsv", "rmsf_mut.tsv", "report.md"]
            missing = [n for n in need if not os.path.exists(os.path.join(path, n))]
            if missing:
                return "fail", "ملفات ناقصة: " + "، ".join(missing)
            res = {}
            for l in open(os.path.join(path, "mutant.pdb")):
                if l.startswith("ATOM") and l[12:16].strip() == "CA":
                    res[int(l[22:26])] = l[17:20]
            if len(res) != 129 or res.get(62) != "TYR":
                return "fail", "mutant.pdb يجب أن يحتوي 129 حمضاً، والحمض 62 فيه TYR."
            for n in ("rmsd_wt.xvg", "rmsd_mut.xvg"):
                r = xvg(os.path.join(path, n))
                if len(r) < 50 or max(r) > 0.6:
                    return "fail", f"{n} قصير أو قيمه كبيرة جداً."
            for n in ("rmsf_wt.tsv", "rmsf_mut.tsv"):
                ok, msg = rmsf_ok(os.path.join(path, n))
                if not ok:
                    return "fail", f"{n}: {msg}"
            if len(open(os.path.join(path, "report.md"), encoding="utf-8").read().split()) < 80:
                return "fail", "report.md قصير جداً. اكتب 80 كلمة على الأقل."
            return "pass", ""
        if kind == "capstone":
            import re
            readme = os.path.join(path, "README.md")
            if not os.path.exists(readme):
                return "fail", "الملف answers/capstone/README.md غير موجود."
            text = open(readme, encoding="utf-8").read()
            heads = [h.strip().lower() for h in re.findall(r"^##\s+(.+)$", text, flags=re.M)]
            need = ["question", "data", "methods", "results", "limitations", "reproduce"]
            missing = [n for n in need if not any(h.startswith(n) for h in heads)]
            if missing:
                return "fail", "أقسام ناقصة في README.md: " + "، ".join(missing)
            if len(text.split()) < 600:
                return "fail", f"README.md فيه {len(text.split())} كلمة. المطلوب 600 على الأقل."
            if not re.search(r"\b(GSE\d+|SRR\d+|SRP\d+|PRJNA\d+|E-MTAB-\d+|AF-[A-Z0-9]+-F\d|[1-9][A-Z][A-Z0-9]{2})\b", text):
                return "fail", "اذكر في README.md أرقام إدخال البيانات العامة (مثل GSE أو SRR أو رقم PDB أو AlphaFold)."
            figs = [f for f in os.listdir(os.path.join(path, "figures"))] if os.path.isdir(os.path.join(path, "figures")) else []
            figs = [f for f in figs if f.lower().endswith(".png") and png_size(os.path.join(path, "figures", f))]
            if len(figs) < 3:
                return "fail", "يجب أن يحتوي مجلد figures/ على 3 صور PNG على الأقل."
            for f in ("run_all.sh", "environment.yml"):
                if not os.path.exists(os.path.join(path, f)):
                    return "fail", f"الملف {f} غير موجود."
            if not any(n.endswith((".py", ".R", ".sh")) for n in os.listdir(os.path.join(path, "scripts"))) if os.path.isdir(os.path.join(path, "scripts")) else True:
                return "fail", "ضع سكربتات التحليل في مجلد scripts/."
            return "pass", ""
        if kind == "fastp":
            rows = read_tsv(path)
            if len(rows) != 6 or not {"sample", "reads_before", "reads_after"} <= set(rows[0]):
                return "fail", ""
            for r in rows:
                b, a = int(r["reads_before"]), int(r["reads_after"])
                if b != 15000 or not (0.9 * b <= a <= b):
                    return "fail", f"أرقام العينة {r['sample']} غير منطقية."
            return "pass", ""
        if kind == "quant":
            tr = truth4()["tpm"]
            for s_, true in tr.items():
                f = os.path.join(path, f"{s_}.quant.sf")
                if not os.path.exists(f):
                    return "fail", f"الملف {s_}.quant.sf غير موجود."
                q = {r["Name"]: float(r["TPM"]) for r in read_tsv(f)}
                genes = sorted(true)
                if set(q) != set(genes):
                    return "fail", f"أسماء الجينات في {s_}.quant.sf غير مكتملة."
                rk = lambda v: {g: i for i, g in enumerate(sorted(genes, key=lambda x: v[x]))}
                ra, rb = rk(q), rk(true)
                n = len(genes)
                rho = 1 - 6 * sum((ra[g] - rb[g]) ** 2 for g in genes) / (n * (n * n - 1))
                if rho < 0.9:
                    return "fail", f"تقديرات {s_} بعيدة عن القيم الحقيقية (Spearman = {rho:.2f})."
            return "pass", ""
        if kind in ("deseq", "cp4"):
            t = truth4()
            up, down = (t["up1"], t["down1"]) if kind == "deseq" else (t["up2"], t["down2"])
            if kind == "cp4" and not os.path.exists(os.path.join(ANS, "cp4_pipeline.sh")):
                return "fail", "سكربت answers/cp4_pipeline.sh غير موجود."
            score, msg = de_score(path, up, down)
            if score is None:
                return "fail", msg
            hits, total, fp = score
            if hits < 0.7 * total:
                return "fail", f"وجدت {hits} من {total} جينات متغيرة حقيقياً. المطلوب 70% على الأقل."
            if fp > 3:
                return "fail", f"عدد كبير من النتائج الإيجابية الكاذبة ({fp})."
            return "pass", ""
        if kind == "enrich":
            rows = read_tsv(path)
            if not rows or "ID" not in rows[0] or "p.adjust" not in rows[0]:
                return "fail", "الأعمدة المطلوبة: ID و p.adjust."
            top = min(rows, key=lambda r: float(r["p.adjust"]))
            return ("pass" if top["ID"] == truth4()["top_term"] else "fail"), ""
        if kind == "vcf_calls":
            calls = set()
            for l in open(path):
                if l.startswith("#") or not l.strip():
                    continue
                f = l.split("\t")
                calls.add((int(f[1]), f[4]))
            snvs = truth4()["snvs"]
            found = sum(1 for p_, r_, a_ in snvs if (p_, a_) in calls)
            extra = len(calls) - found
            if found < 9 or extra > 3:
                return "fail", f"وجدت {found} من 10 متغيرات حقيقية، و{extra} استدعاءات زائدة."
            return "pass", ""
        if kind == "quarto":
            text = open(path, encoding="utf-8").read()
            if not text.lstrip().startswith("---") or "title:" not in text.split("---")[1]:
                return "fail", "الملف يجب أن يبدأ بترويسة YAML فيها title."
            if text.count("```{r") < 3:
                return "fail", "تحتاج 3 كتل كود R على الأقل."
            html = path[:-4] + ".html"
            if not os.path.exists(html) or os.path.getmtime(html) < os.path.getmtime(path):
                return "fail", "لم تجد answers/3.6.html أحدث من الملف. شغّل: quarto render answers/3.6.qmd"
            return "pass", ""
        if kind == "notebook":
            nb = json.load(open(path))
            cells = [c for c in nb.get("cells", []) if c.get("cell_type") == "code" and "".join(c.get("source", "")).strip()]
            if len(cells) < 3 or not any(c.get("cell_type") == "markdown" for c in nb.get("cells", [])):
                return "fail", "الدفتر يحتاج 3 خلايا كود على الأقل وخلية شرح (Markdown) واحدة."
            for c in cells:
                if c.get("execution_count") is None:
                    return "fail", "بعض الخلايا لم تُشغَّل. استخدم Restart & Run All ثم احفظ."
                if any(o.get("output_type") == "error" for o in c.get("outputs", [])):
                    return "fail", "في الدفتر خلية تنتهي بخطأ."
            last = cells[-1].get("outputs", [])
            text = ""
            for o in last:
                if o.get("output_type") == "stream":
                    text += "".join(o.get("text", ""))
                elif "data" in o:
                    text += "".join(o["data"].get("text/plain", ""))
            return ("pass" if digest(ex, text) == EXPECTED[ex] else "fail"), ""
        if kind == "text":
            return ("pass" if digest(ex, open(path).read()) == EXPECTED[ex] else "fail"), ""
        box = sandbox()
        try:
            if kind == "output":
                out = run(interp(fname) + [os.path.join("answers", fname)], box).stdout
                return ("pass" if digest(ex, out) == EXPECTED[ex] else "fail"), ""
            if kind == "structure":
                run(["bash", os.path.join("answers", fname)], box)
                p = os.path.join(box, "project")
                for d in ("raw", "results", "scripts"):
                    if not os.path.isdir(os.path.join(p, d)):
                        return "fail", f"المجلد project/{d} غير موجود."
                raw = sorted(os.listdir(os.path.join(p, "raw")))
                orig = sorted(os.listdir(os.path.join(box, "data", "reads")))
                if raw != orig:
                    return "fail", "project/raw يجب أن يحتوي على الملفات الاثني عشر نفسها."
                runsh = os.path.join(p, "scripts", "run.sh")
                if not (os.path.isfile(runsh) and os.access(runsh, os.X_OK)):
                    return "fail", "run.sh غير موجود أو غير قابل للتنفيذ."
                return "pass", ""
            rng = random.Random()
            if kind == "pyfunc":
                tests = ["", "acgt", "GGGG", "ATNNGC"] + ["".join(rng.choice("ACGTacgtN") for _ in range(rng.randint(1, 60))) for _ in range(20)]
                code = ("import json, sys; sys.path.insert(0, 'answers'); import seqtools as m; "
                        "t = json.loads(sys.argv[1]); "
                        "print(json.dumps([[round(m.gc_content(x), 4), m.reverse_complement(x)] for x in t]))")
                r = run([sys.executable, "-c", code, json.dumps(tests)], box)
                if r.returncode != 0:
                    return "fail", "تعذّر استدعاء الدالتين: " + (r.stderr.strip().splitlines() or [""])[-1][:120]
                got = json.loads(r.stdout)
                comp = {"A": "T", "T": "A", "G": "C", "C": "G", "N": "N"}
                for x, (gc, rc) in zip(tests, got):
                    u = x.upper()
                    exp_gc = 100 * (u.count("G") + u.count("C")) / len(u) if u else 0.0
                    if abs(gc - exp_gc) > 0.001:
                        return "fail", f"gc_content({x!r}) أعطت {gc} والمتوقع {exp_gc:.4f}."
                    if rc != "".join(comp[b] for b in reversed(u)):
                        return "fail", f"reverse_complement({x!r}) غير صحيحة."
                return "pass", ""
            if kind == "fasta_script":
                f = os.path.join(box, "t.fasta")
                exp = []
                with open(f, "w") as fh:
                    for k in range(rng.randint(3, 9)):
                        name = f"seq{k + 1}"
                        seq = "".join(rng.choice("ACDEFGHIKLMNPQRSTVWY") for _ in range(rng.randint(10, 250)))
                        fh.write(f">{name} test protein\n")
                        for j in range(0, len(seq), 60):
                            fh.write(seq[j:j + 60] + "\n")
                        exp.append(f"{name} {len(seq)}")
                out = run(interp(fname) + [os.path.join("answers", fname), f], box).stdout
                return ("pass" if norm(out) == "\n".join(exp) else "fail"), ""
            if kind == "png_script":
                run(interp(fname) + [os.path.join("answers", fname)], box)
                png = os.path.join(box, PNG_OUT[ex])
                if not os.path.exists(png):
                    return "fail", f"لم يُنشأ الملف {PNG_OUT[ex]}."
                size = png_size(png)
                if not size or size[0] < 300 or size[1] < 200:
                    return "fail", "الملف ليس صورة PNG صالحة أو أنها صغيرة جداً."
                return "pass", ""
            if kind == "cp2":
                gff, vcf, by_type, per_gene = fake_gff_vcf(box, rng)
                out = os.path.join(box, "cp2_out")
                r = run(interp(fname) + [os.path.join("answers", fname), vcf, gff, out], box)
                vc = os.path.join(out, "variant_counts.tsv")
                pg = os.path.join(out, "per_gene.tsv")
                if not os.path.exists(vc) or not os.path.exists(pg):
                    return "fail", "لم يُنشأ variant_counts.tsv أو per_gene.tsv. " + (r.stderr.strip().splitlines() or [""])[-1][:100]
                exp_vc = "feature_type n_variants\n" + "\n".join(f"{t} {by_type[t]}" for t in ("gene", "exon", "CDS", "intergenic"))
                if norm(open(vc).read()) != exp_vc:
                    return "fail", "الأرقام في variant_counts.tsv غير صحيحة."
                exp_pg = "gene_id n_variants\n" + "\n".join(f"{g} {n}" for g, n in sorted(per_gene.items(), key=lambda x: (-x[1], x[0])))
                if norm(open(pg).read()) != norm(exp_pg):
                    return "fail", "per_gene.tsv غير صحيح أو غير مرتب كما هو مطلوب."
                for name in ("by_feature.png", "qual_hist.png"):
                    pth = os.path.join(out, name)
                    if not os.path.exists(pth) or not png_size(pth):
                        return "fail", f"الصورة {name} غير موجودة أو غير صالحة."
                return "pass", ""
            if kind == "cp3":
                import numpy as np
                genes, nsamp = rng.randint(250, 350), rng.choice([8, 10, 12])
                conds = ["control"] * (nsamp // 2) + ["heat"] * (nsamp // 2)
                names = [f"X{k + 1:02d}" for k in range(nsamp)]
                mat = []
                for g in range(genes):
                    base = rng.choice([5, 20, 80, 300, 1200])
                    fold = rng.choice([1] * 7 + [4, 0.25])
                    mat.append([max(0, int(round(base * (fold if c == "heat" else 1) * rng.uniform(0.6, 1.4)))) + 1 for c in conds])
                cf, sf = os.path.join(box, "c.tsv"), os.path.join(box, "s.tsv")
                with open(cf, "w") as fh:
                    fh.write("gene_id\t" + "\t".join(names) + "\n")
                    for g, row in enumerate(mat):
                        fh.write(f"G{g + 1:04d}\t" + "\t".join(map(str, row)) + "\n")
                with open(sf, "w") as fh:
                    fh.write("sample_id\tcondition\n")
                    for n, c in zip(names, conds):
                        fh.write(f"{n}\t{c}\n")
                m = np.array(mat, dtype=float)
                lc = np.log2(m / m.sum(axis=0) * 1e6 + 1)
                top = lc[np.argsort(-lc.var(axis=1, ddof=1), kind="stable")[:200]]
                x = top.T - top.T.mean(axis=0)
                u, d, _ = np.linalg.svd(x, full_matrices=False)
                pc1 = u[:, 0] * d[0]
                out = os.path.join(box, "cp3_out")
                r = run(interp(fname) + [os.path.join("answers", fname), cf, sf, out], box)
                sc = os.path.join(out, "pca_scores.tsv")
                if not os.path.exists(sc):
                    return "fail", "لم يُنشأ pca_scores.tsv. " + (r.stderr.strip().splitlines() or [""])[-1][:100]
                rows = [l.split() for l in open(sc).read().strip().splitlines()]
                if rows[0][:2] != ["sample_id", "PC1"] or [r_[0] for r_ in rows[1:]] != names:
                    return "fail", "أعمدة pca_scores.tsv أو أسماء العينات أو ترتيبها غير صحيحة."
                got = np.array([float(r_[1]) for r_ in rows[1:]])
                if not np.allclose(np.abs(got), np.abs(pc1), atol=1e-3 * max(1, np.abs(pc1).max())):
                    return "fail", "قيم PC1 لا تطابق الحساب المتوقع."
                for name in ("pca.png", "heatmap.png"):
                    pth = os.path.join(out, name)
                    if not os.path.exists(pth) or not png_size(pth):
                        return "fail", f"الصورة {name} غير موجودة أو غير صالحة."
                return "pass", ""
            if kind == "gc_script":
                for k in range(3):
                    f = os.path.join(box, f"test{k}.fastq.gz")
                    _, _, gc = fake_fastq(f, rng)
                    out = run(["bash", os.path.join("answers", fname), f], box).stdout.strip()
                    try:
                        if abs(float(out) - gc) > 0.011:
                            return "fail", f"على ملف اختبار جديد توقعنا {gc:.2f} وحصلنا على {out}."
                    except ValueError:
                        return "fail", f"الناتج ليس رقماً: {out[:40]!r}"
                return "pass", ""
            if kind == "summary_script":
                d = os.path.join(box, "testreads")
                os.makedirs(d)
                exp = {}
                for k in range(rng.randint(2, 4)):
                    n = f"T{k + 1:02d}.fastq.gz"
                    exp[n] = fake_fastq(os.path.join(d, n), rng)
                out = run(["bash", os.path.join("answers", fname), d], box).stdout.strip().splitlines()
                if not out or out[0].split() != ["file", "reads", "mean_length", "gc_percent"]:
                    return "fail", "سطر العناوين غير صحيح."
                rows = [r.split() for r in out[1:] if r.strip()]
                if [r[0] for r in rows] != sorted(exp):
                    return "fail", "أسماء الملفات أو ترتيبها غير صحيح."
                for r in rows:
                    n, ml, gc = exp[r[0]]
                    if int(r[1]) != n or abs(float(r[2]) - ml) > 0.051 or abs(float(r[3]) - gc) > 0.011:
                        return "fail", f"القيم غير صحيحة في سطر {r[0]}."
                return "pass", ""
        finally:
            shutil.rmtree(box, ignore_errors=True)
    except subprocess.TimeoutExpired:
        return "fail", "استغرق السكربت وقتاً طويلاً جداً."
    except Exception as e:  # keep the checker friendly
        return "fail", f"خطأ أثناء الفحص: {e}"
    return "fail", ""


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ci = "--ci" in sys.argv
    summary = None
    if "--summary" in sys.argv:
        summary = sys.argv[sys.argv.index("--summary") + 1]
        args = [a for a in args if a != summary]
    chosen = [e for e in EXERCISES if not args or any(e == a or e.startswith(a + ".") or e.startswith(a) for a in args)]
    icons = {"pass": "✅ صحيح", "fail": "❌ غير صحيح", "todo": "⏳ لم يُحلّ بعد", "skip": "⏭️  يُفحص على حاسوبك فقط"}
    results, failed = [], 0
    for ex in chosen:
        if ci and EXERCISES[ex][3]:
            status, msg = "skip", ""
        else:
            status, msg = check(ex)
        if status == "fail":
            failed += 1
            msg = msg or EXERCISES[ex][2]
        results.append((ex, status, msg))
        print(f"{ex:<5} {icons[status]}" + (f"  — {msg}" if status == "fail" else ""))
    done = sum(1 for _, s, _ in results if s == "pass")
    total = sum(1 for _, s, _ in results if s != "skip")
    print(f"\nالنتيجة: {done} من {total} تمارين صحيحة.")
    milestones = ["cp1", "cp2", "cp3", "cp4", "cp5", "cap"]
    passed = {ex for ex, st, _ in results if st == "pass"}
    if all(m in [e for e, _, _ in results] for m in milestones):
        if all(m in passed for m in milestones):
            print("🎓 كل مشاريع المراحل والمشروع الختامي ناجحة فحصاً آلياً. أرسل رابطك للمراجعة النهائية.")
        else:
            left = [m for m in milestones if m not in passed]
            print("المتبقي قبل المراجعة النهائية: " + "، ".join(left))
    if summary:
        with open(summary, "a") as fh:
            fh.write("| Exercise | Result |\n|---|---|\n")
            for ex, s, _ in results:
                fh.write(f"| {ex} | {icons[s]} |\n")
            fh.write(f"\n**{done} / {total}** correct\n")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
