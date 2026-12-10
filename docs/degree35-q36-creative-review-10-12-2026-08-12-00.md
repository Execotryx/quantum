# Degree-35 review of signed arithmetic and return phase repairs

Creative Investigator completed its practical investigation for **$4.75**.
It recommended signed add/subtract multiplication and suggested testing
whether the frozen Q36 schedule contains a Horner multiply whose rows still
pay for a separate partial-product AND. Astra 6.2 reviewed the report against
the licensed source family and the exact native Q36 instructions. The
recommendation concerns a source schedule that still needs to be identified.
[Original investigation report](evidence/aggregate36-20261126/creative-q36-structural-redesign-20261210.md)
· [Litinski's controlled add/subtract construction](https://arxiv.org/abs/2410.00899)

## Direct native check

The pinned Q36 assembly has **234** detected sign-complement frames.
Matched pairs surround **57 prefix** and **43 return** windows. Those
interiors account for **418** and **329** mean charged gates, respectively,
as priced by the exact Boolean guard counter. The separate majority-cell
census found **518** unconditional one-CCX carry cells. For example, the
frame at physical line 1,460 already surrounds a seven-cell one-product
carry chain. Replacing every matched window above its `width − 1` proxy
by that proxy would remove only **27** mean gates. This is a comparator
for matched windows. Arithmetic interfaces and any savings in the other
**686.25** mean gates require separate evidence.
[Frame and carry audit](evidence/aggregate36-20261126/invsqrt-v245-q36-sign-frames-cloud.json)
· [Audit driver](../tools/invsqrt_q36_sign_frame_audit.py)

Google Cloud Shell and E-backed WSL produced byte-identical JSON receipts.
The receipt SHA-256 is
`9367e2a930cbdffe24dee8512c40841d45ec3ca7136c943b7dd79d2d0020f9f4`.
Pyright, Ruff, and the focused fixture passed.

The first-generation signed-row substitution was already measured on the
source-backed Q39 circuit. Each of its twelve replaced rows rose from
**7** to **13** Toffolis. The complete width stayed at **39** and the
priced cost rose **4.55%**. The Q36 audit covers different bytes and finds
that the same sign-complement technique is already present in many native
windows. There is no evidence for the report's estimated 180–260-gate
opportunity in this member.
[Earlier complete signed-row experiment](degree35-invsqrt-incumbent-rows-27-11-2026-02-25-56.md)

## Source lineage and next resource gate

The exact `19ac00a3612d` notebook copy from Ertuğrul Özer imports compiled
bytes. Maoxin123's Q36 parent uses family-C arithmetic with a consuming
root, correction dividers, a folded signed higher-order correction and a
final divider. Elias T.-H. Shieh and goodpjw2008 contributed native edits
to that lineage. Aaron Flouro's release notice credits the H1-return
pre-block CCZ fold. ThemBones' separately released Q39 generator provides
editable `chain_y` and H1c correction models for a source-level study. Its
live-wire roles need to be identified on the exact Q36 bytes before using
it to design a replacement.
[Maoxin123 source](https://www.kaggle.com/code/maoxin123/qcc-33-632-3-220-ccx-chemistry-loader)
· [Aaron Flouro release](https://www.kaggle.com/datasets/aaronflouro/vqcc-33-62172-bundle/versions/2)
· [Özer public assembly](https://www.kaggle.com/code/ozertuu/google-quantum-ai-vqcc-33-63185-sota-apex)
· [ThemBones' source generators](https://www.kaggle.com/datasets/danishlynxthembones/vqcc-thembones-milestone-generators/versions/2)

The exact return has **135.75** mean guarded CCX and CCZ cost. A drop to
**56,479.32** at Q36 needs **85.63** fewer mean equivalents even with ideal
margin or **101.35** fewer at the observed margin. Halving every guarded
return charge would save only **67.875**. Astra found 122 locally isomorphic
copies of the return motif at lines 23,333–23,353. Together they account
for **20.5** mean gates. With clean `q35`, the sample motif already realizes
a cubic phase with one charged product per active execution. A credible
improvement would need cancellation across several distinct phases or a
proven dependency in their live wires. The audit leaves the component and
the best complete cloud score of **33.20483975** at their recorded prices.
[Guard-weighted Q36 stage accounting](evidence/aggregate36-20261126/invsqrt-v245-band-profile-cloud.json)
· [Budget and comparison](degree35-evidence-frontier-v2-10-12-2026-07-44-00.md)
