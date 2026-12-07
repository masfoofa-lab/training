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
import gzip, hashlib, os, platform, random, shutil, subprocess, sys, tempfile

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
}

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
        if kind == "text":
            return ("pass" if digest(ex, open(path).read()) == EXPECTED[ex] else "fail"), ""
        box = sandbox()
        try:
            if kind == "output":
                out = run(["bash", os.path.join("answers", fname)], box).stdout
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
    if summary:
        with open(summary, "a") as fh:
            fh.write("| Exercise | Result |\n|---|---|\n")
            for ex, s, _ in results:
                fh.write(f"| {ex} | {icons[s]} |\n")
            fh.write(f"\n**{done} / {total}** correct\n")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
