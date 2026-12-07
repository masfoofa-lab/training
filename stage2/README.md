# المرحلة 2 · بايثون للمعلوماتية الحيوية (الأسابيع 4–6)

في نهاية هذه المرحلة تستطيع أن تكتب أدوات بايثون تقرأ ملفات FASTA و FASTQ و VCF و GFF، وتحلل جداول كبيرة بـ pandas، وترسم نتائجك بأشكال واضحة.

| الدرس | الموضوع | التمارين |
|---|---|---|
| [2.1](2.1-basics.md) | المتغيرات والقوائم والقواميس والدوال | 2.1 |
| [2.2](2.2-scripts.md) | سكربتات تعمل من الطرفية | 2.2 |
| [2.3](2.3-files.md) | قراءة الملفات وكتابتها، والملفات المضغوطة | 2.3 |
| [2.4](2.4-pandas.md) | الجداول بـ pandas | 2.4a، 2.4b |
| [2.5](2.5-plots.md) | الرسوم البيانية بـ matplotlib | 2.5 |
| [2.6](2.6-biopython.md) | Biopython | 2.6 |
| [2.7](2.7-jupyter.md) | دفاتر Jupyter وعادات العمل الجيدة | 2.7 |
| [المشروع](checkpoint-2.md) | المتغيرات حسب نوع المنطقة الجينية | cp2 |

**قبل البدء:** تأكد أن المكتبات مثبتة في بيئتك:

```bash
conda activate masfoofa
python3 -c "import pandas, matplotlib, Bio; print('ready')"
```

إذا ظهر خطأ:

```bash
mamba install -c conda-forge -c bioconda pandas matplotlib seaborn biopython jupyterlab -y
```

كل سكربتات الإجابة تُشغَّل من مجلد المستودع الرئيسي، فاكتب مسارات البيانات مثل `data/counts.tsv`.
