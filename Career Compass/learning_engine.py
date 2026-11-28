import random

from careers import tasks_for_career


_COMMON_QUESTIONS = [
    {
        "dimension": "analytical",
        "level": 1,
        "prompt": "A pilot program reports a 24% improvement, but participants volunteered and there was no comparison group. Which conclusion is best supported?",
        "options": [
            "The pilot is promising, but selection effects and the missing comparison prevent attributing the change to the program.",
            "The program caused a 24% improvement because participants completed it.",
            "The result proves the program will work equally well in the wider population.",
            "The percentage is unusable unless the pilot had thousands of participants.",
        ],
        "answer": 0,
        "explanation": "A before-and-after result without a comparison group cannot separate the program's effect from selection, time, or other changes.",
    },
    {
        "dimension": "analytical",
        "level": 1,
        "prompt": "A screening tool is used where only 1 in 500 cases has the condition. It catches most true cases, but produces many false positives. What should be checked before interpreting a positive result?",
        "options": [
            "The positive predictive value at this prevalence and the consequences of follow-up testing.",
            "Only the tool's sensitivity, because high sensitivity makes a positive result conclusive.",
            "Only its overall accuracy, without separating false positives from false negatives.",
            "Whether the positive score is higher than the average score in the study.",
        ],
        "answer": 0,
        "explanation": "When the condition is rare, even a sensitive tool can produce many false positives; predictive value depends on prevalence and error costs.",
    },
    {
        "dimension": "detail",
        "level": 1,
        "prompt": "Two reports give different national employment figures. One counts people employed at any point in a year; the other counts people employed in a survey week. What is the first sound comparison step?",
        "options": [
            "Align the population, reference period, definitions, and collection methods before comparing the numbers.",
            "Average the two figures to reduce measurement noise.",
            "Prefer the larger sample without checking what each sample represents.",
            "Treat the difference as a trend because the reports use different methods.",
        ],
        "answer": 0,
        "explanation": "Different definitions and reference periods measure different quantities; they must be reconciled before the values can be compared.",
    },
    {
        "dimension": "analytical",
        "level": 1,
        "prompt": "A training course has a high completion rate, but learners were allowed to stop reporting their outcomes at any time. Which follow-up best addresses the main uncertainty?",
        "options": [
            "Report who is missing and compare follow-up rates and outcomes across relevant groups.",
            "Treat completers as representative because they finished the course.",
            "Count every person lost to follow-up as a successful placement.",
            "Use the completion rate as a substitute for employment outcomes.",
        ],
        "answer": 0,
        "explanation": "Missing outcomes can be systematic; examining attrition and subgroup follow-up helps assess whether the reported result is biased.",
    },
    {
        "dimension": "detail",
        "level": 1,
        "prompt": "A chart shows a sharp rise after its vertical axis is truncated. What should you inspect before repeating its headline?",
        "options": [
            "The full axis scale, absolute values, time window, and denominator.",
            "The colors and labels, since clear styling confirms the scale.",
            "Only the percentage change, because percentages remove scale effects.",
            "Whether the plotted line has enough points to look smooth.",
        ],
        "answer": 0,
        "explanation": "Axis range, denominator, and time window determine what a visual change means; a cropped axis can exaggerate its apparent size.",
    },
    {
        "dimension": "people",
        "level": 1,
        "prompt": "A group-wide result improves, while one subgroup's result falls. What is the most responsible next analysis?",
        "options": [
            "Check subgroup sample sizes, uncertainty, baseline differences, and whether the intervention worked differently.",
            "Use the group average because it is based on more observations.",
            "Conclude the subgroup is an outlier and exclude it from the report.",
            "Assume the subgroup difference is causal because it moved in the opposite direction.",
        ],
        "answer": 0,
        "explanation": "Aggregate results can mask uneven effects; subgroup estimates need uncertainty and baseline context before drawing conclusions.",
    },
    {
        "dimension": "analytical",
        "level": 1,
        "prompt": "A small experiment tests 20 outcomes and highlights the one with p < .05. What should strengthen the claim?",
        "options": [
            "A pre-specified primary outcome or an appropriate multiple-comparison correction, followed by replication.",
            "A larger effect estimate selected from the 20 outcomes.",
            "A post-hoc explanation for why the highlighted outcome was expected.",
            "Reporting only the significant result so readers are not distracted.",
        ],
        "answer": 0,
        "explanation": "Trying many outcomes increases false-positive risk; pre-specification, correction, and independent replication make the evidence more credible.",
    },
    {
        "dimension": "organization",
        "level": 1,
        "prompt": "A project has a fixed budget and two proposals: one offers a large uncertain benefit, the other a smaller reliable benefit. What makes the decision auditable?",
        "options": [
            "Compare expected benefit, uncertainty, downside, and reversibility against an agreed objective.",
            "Choose the proposal with the largest best-case benefit.",
            "Choose the proposal with the narrowest estimate, regardless of impact.",
            "Avoid recording assumptions so the team can adapt later.",
        ],
        "answer": 0,
        "explanation": "A decision record that makes the objective, assumptions, uncertainty, and downside visible supports reasoned trade-offs.",
    },
    {
        "dimension": "detail",
        "level": 1,
        "prompt": "A public dataset changes its definition halfway through the series. What is the most defensible trend analysis?",
        "options": [
            "Locate the series break, document the definition change, and compare only compatible periods or use an official bridge.",
            "Connect every point because the field name is unchanged.",
            "Rescale the post-change values until the line looks continuous.",
            "Drop the date labels and compare the overall direction.",
        ],
        "answer": 0,
        "explanation": "A changed measurement definition creates a break in comparability; the break must be handled transparently, not smoothed away.",
    },
    {
        "dimension": "people",
        "level": 1,
        "prompt": "A policy is evaluated using records from people who could access the service. Which limitation should be stated?",
        "options": [
            "The findings may not transfer to people excluded by access, eligibility, or missing records.",
            "The findings apply to everyone because the records are real-world data.",
            "The limitation disappears if the dataset contains many records.",
            "The evaluation is invalid unless it uses a randomized trial.",
        ],
        "answer": 0,
        "explanation": "Large datasets can still omit systematically excluded populations; sample size does not establish representativeness.",
    },
    {
        "dimension": "detail",
        "level": 2,
        "prompt": "A survey weights respondents to match the population on age and region. Non-response is still related to income within those groups. What follows?",
        "options": [
            "The weighting may not remove non-response bias; compare response patterns and test sensitivity to plausible missing outcomes.",
            "Matching age and region guarantees an unbiased estimate.",
            "The estimate is unbiased if the weighted sample size is large.",
            "The income relationship should be ignored because it was not a weighting variable.",
        ],
        "answer": 0,
        "explanation": "Weighting corrects only the imbalances it models; outcome-related non-response within weighting cells can remain a source of bias.",
    },
    {
        "dimension": "analytical",
        "level": 2,
        "prompt": "A team repeatedly checks a dashboard and stops a trial as soon as the result becomes significant. Which change best reduces false-positive risk?",
        "options": [
            "Use a pre-specified sample size or a sequential-testing method with valid stopping boundaries.",
            "Keep the same p-value threshold but check the dashboard less carefully.",
            "Run more variants and retain only the strongest result.",
            "Stop whenever the confidence interval first excludes zero.",
        ],
        "answer": 0,
        "explanation": "Repeated unadjusted significance checks inflate false-positive risk; planned stopping rules or valid sequential methods address it.",
    },
    {
        "dimension": "analytical",
        "level": 2,
        "prompt": "A model performs well on a random train/test split, but many records from the same person appear in both sets. What is the key risk?",
        "options": [
            "Identity-specific information can leak across the split; evaluate with person-level or time-appropriate separation.",
            "The model is necessarily underfit because both sets have similar records.",
            "The random split proves the model will generalize to new people.",
            "Only class balance matters once uÛ^¹¶‰žËkºwµç[ØÛÝ[ÈHÛÝ[\Š
CBˆÙ[‹ÛÜ™ØÛÝ[ÈHY˜][XÝ
ÛÝ[\ŠCBˆÙ[‹›ØØX[\žHHÙ]

CBˆ›ÜˆX™[Ø[\\È[ˆ^[\\Ëš][\Ê
NƒBˆ›ÜˆØ[\H[ˆØ[\\ÎƒBˆÛÜ™ÈHÝÚÙ[œÊØ[\JCBˆÙ[‹™ØÝ[Y[ØÛÝ[ÖÛX™[H
ÏHCBˆÙ[‹ÛÜ™ØÛÝ[ÖÛX™[K\]JÛÜ™ÊCBˆÙ[‹›ØØX[\žK\]JÛÜ™ÊCBˆÙ[‹Ý[ÙØÝ[Y[ÈHÝ[JÙ[‹™ØÝ[Y[ØÛÝ[Ë˜[Y\Ê
JCBƒBˆYˆ™YXÝ
Ù[‹^
NƒBˆÛÜ™ÈHÝÚÙ[œÊ^
CBˆYˆ›ÝÛÜ™ÎƒBˆ™]\›ˆ˜Ø\™Y\—Ùš]ƒBˆ›ØØX[\žWÜÚ^™HH[ŠÙ[‹›ØØX[\žJH
ÈCBˆØÛÜ™YH×CBˆ›ÜˆX™[ØÝ[Y[ØÛÝ[[ˆÙ[‹™ØÝ[Y[ØÛÝ[Ëš][\Ê
NƒBˆÝ[ÝÛÜ™ÈHÝ[JÙ[‹ÛÜ™ØÛÝ[ÖÛX™[K˜[Y\Ê
JCBˆØÛÜ™HHX]›ÙÊØÝ[Y[ØÛÝ[ÈÙ[‹Ý[ÙØÝ[Y[ÊCBˆ›ÜˆÛÜ™[ˆÛÜ™ÎƒBˆØÛÜ™H
ÏHX]›ÙÊBˆ
Ù[‹ÛÜ™ØÛÝ[ÖÛX™[VÝÛÜ™H
ÈJCBˆÈ
Ý[ÝÛÜ™È
È›ØØX[\žWÜÚ^™JCBˆ
CBˆØÛÜ™Y˜\[™

ØÛÜ™KX™[
JCBˆ™]\›ˆX^
ØÛÜ™Y
VÌWCBƒBƒB—ÒS•S•ÓSÑSH[[Û\ÜÚYšY\ŠÕRS’S‘×ÑVSTTÊCBƒBƒB™YˆÛ\ÜÚYžWÚ[[
Y\ÜØYÙJNƒBˆ™]\›ˆÒS•S•ÓSÑSœ™YXÝ
Y\ÜØYÙJCBƒBƒB™YˆØÛÜÙ\ÝØØ\™Y\ŠY\ÜØYÙKØ\™Y\œËÙ[XÝYØØ\™Y\ŠNƒBˆYˆ\Ú[œÝ[˜ÙJÙ[XÝYØØ\™Y\‹ÝŠNƒBˆÙ[XÝYØØ\™Y\ˆH™^

Ø\™Y\ˆ›ÜˆØ\™Y\ˆ[ˆØ\™Y\œÈYˆØ\™Y\–ÈšY—HOHÙ[XÝYØØ\™Y\ŠK›Û™JCBˆ\›\ÈHÙ]
ÝÚÙ[œÊY\ÜØYÙJJCBˆYˆ\›\ÎƒBˆ˜[šÙYH×CBˆ›ÜˆØ\™Y\ˆ[ˆØ\™Y\œÎƒBˆ\ØÜš\[Û—Ý\›\ÈHÙ]
BˆÝÚÙ[œÊBˆˆ‹š›Ú[ŠBˆÃBˆØ\™Y\–È]H—KBˆØ\™Y\–È˜Ø]YÛÜžH—KBˆØ\™Y\–È™\ØÜš\[Ûˆ—KBˆˆ‹š›Ú[ŠØ\™Y\‹™Ù]
œÝ™[™ÝÈ‹×JJKBˆCBˆ
CBˆ
CBˆ
CBˆÝ™\›\H[Š\›\È	ˆ\ØÜš\[Û—Ý\›\ÊHÈX]œÜ\
BˆX^
K[Š\›\ÊH
ˆ[Š\ØÜš\[Û—Ý\›\ÊJCBˆ
CBˆ˜[šÙY˜\[™

Ý™\›\Ø\™Y\ŠJCBˆ˜[šÙYœÛÜ
Ù^O[[X™H™\Ý[ˆ™\Ý[ÌK™]™\œÙOUYJCBˆYˆ˜[šÙY[™˜[šÙYÌVÌHˆƒBˆ™]\›ˆ˜[šÙYÌVÌWCBˆ™]\›ˆÙ[XÝYØØ\™Y\ƒBƒBƒB™YˆY[Ü—Ü™\JY\ÜØYÙKÙ[XÝYØØ\™Y\S›Û™JNƒBˆYˆ\Ú[œÝ[˜ÙJÙ[XÝYØØ\™Y\‹ÝŠNƒBˆÙ[XÝYØØ\™Y\ˆH™^

Ø\™Y\ˆ›ÜˆØ\™Y\ˆ[ˆÐT‘QT”ÈYˆØ\™Y\–ÈšY—HOHÙ[XÝYØØ\™Y\ŠK›Û™JCBˆ[[HÛ\ÜÚYžWÚ[[
Y\ÜØYÙJCBˆ™[]˜[ØØ\™Y\ˆHØÛÜÙ\ÝØØ\™Y\ŠY\ÜØYÙKÐT‘QT”ËÙ[XÝYØØ\™Y\ŠCBˆ]HH™[]˜[ØØ\™Y\–È]H—HYˆ™[]˜[ØØ\™Y\ˆ[ÙH›Û™CBƒBˆYˆ[[OH›Ý™\Ú[YYŽƒBˆ™]\›ˆ
Bˆ–[ÝHÈ›Ý™YYÈXÚYH[Ý\ˆÚÛH]\™HÙ^KˆXÚÈÛ™HL8 $ÌMHZ[]HƒBˆ™^\š[Y[[ˆ\ÙHÚ][ÝHX\›¸ %›Ý™\ÜÝ\™x %ÈÚÛÜÙHH™^Ý\ˆƒBˆ’]\ÈÛÛ\][H™X\ÛÛ˜X›HÈ]\ÙHÜˆÚ[™ÙH\™XÝ[Û‹ˆƒBˆ
CBˆYˆ[[OH›X\›š[™ÈŽƒBˆš\œÝÜÝ\H™[]˜[ØØ\™Y\–È™š\œÝÜÝ\—HYˆ™[]˜[ØØ\™Y\ˆ[ÙH
Bˆ˜ÚÛÜÙHÛ™H›ÛH][\™\ÝÈ[ÝH[™š[™H™YÚ[›™\ˆ\ÜÛÛˆX›Ý]]ƒBˆ
CBˆ™]\›ˆ
Bˆˆ”Ý\Ú]Û™HÛX[X\›š[™ÈÛØ[ˆÙš\œÝÜÝ\HƒBˆY\Ø\™Üš]H™YH[™ÜÈ[ÝHX\›™Y[™Û™H]Y\Ý[Ûˆ[ÝHÝ[]™KˆƒBˆ•HX\›š[™ÈÜš[Ûˆ[Ý\ˆ\ÚÜÈYÙHØ[ˆ[[ÝHXZÙH]ÛÛ˜Ü™]KˆƒBˆ
CBˆYˆ[[OHš›Ø—ÜÙX\˜ÚŽƒBˆ™]\›ˆ
Bˆˆ‘›ÜˆÝ]HÜˆ	ØH›ÛH][\™\ÝÈ[ÝIßKÝ\žHÛÛXÝ[™È]šY[˜ÙHÙˆ[Ý\ˆƒBˆÛÜšÎˆH›Ú™XÝHÚÜ™Y›XÝ[ÛˆÛˆ[Ý\ˆ›ØÙ\ÜË[™HÚÚ[È[ÝH˜XÝXÙYˆƒBˆ•[ˆ˜YH™]È]Y\Ý[ÛœÈ›ÜˆÛÛY[Û™H[ˆHšY[ˆ™\]Z\™[Y[È˜\žHžH[\ÞY\ˆƒBˆ˜[™ØØ][Û‹ÛÈÚXÚÈÝ\œ™[ØØ[ÝZY[˜ÙH™Y›Ü™H\Z[™ËˆƒBˆ
CBˆYˆ[[OHÛÜš×Ù[š\›Û›Y[ŽƒBˆ™]\›ˆ
Bˆˆ‘›ÜˆÝ]HÜˆ	ØHØ\™Y\ˆ[ÝH\™HÛÛœÚY\š[™ÉßK^K]ËY^HÛÜšÈØ[ˆ˜\žHÝXœÝ[X[HƒBˆ˜žH[\ÞY\ˆ[™ØØ][Û‹ˆÛÛ\\™HH™]ÈÝ\œ™[›ÛH\ØÜš\[ÛœË›Ý[™È™XÝ\œš[™ÈƒBˆ\ÚÜËÛÜšÈÙ][™ËÛÛX›Ü˜][Û‹[™˜Z[š[™È™\]Z\™[Y[ÎÈ[ˆ\ÚÈH˜XÝ][Û™\ˆƒBˆÚ]Ý\œš\ÙY[H[ÜÝˆƒBˆ
CBˆYˆ]NƒBˆ™]\›ˆ
Bˆˆ–[Ý\ˆÝ\œ™[\™XÝ[Ûˆ\ÈÝ]_Kˆ™X]]\ÈH\Ý\Ú\Ë›ÝHX™[ˆÛÛ\\™HƒBˆHZ[H™\ÜÛœÚXš[]Y\ÈÚ]Ú]Ú]™\È[ÝH[™\™ÞK[™žHÛ™HÛX[›Ú™XÝ™Y›Ü™HƒBˆ›XZÚ[™ÈHšYÙÙ\ˆÛÛ[Z]Y[ˆÚ]\Ùˆ\È]ÛÝ[[ÝHZÙHÈ^[Z[™Hš\œÝÈƒBˆ
CBˆ™]\›ˆ
BˆH\ÙY[™^Ý\\ÈÈÛÛ\]HH\ÜÙ\ÜÛY[[ˆÛÛ\\™HHÝYÙÙ\ÝYØ\™Y\œÈžHƒBˆZ\ˆXÝX[™\ÜÛœÚXš[]Y\ø %›Ý\ÝZ\ˆ]\ËˆÚ]Ú[™ÙˆÛÜšÈÛÝ[[ÝHZÙHÈƒBˆ›X\›ˆ[Ü™HX›Ý]ÈƒBˆ
CBƒBƒB™Yˆ\ÝÜ™]šY]×Ü™\JZ\ÝZÙ\ËÙ[XÝYØØ\™Y\S›Û™JNƒBˆ]HHÙ[XÝYØØ\™Y\–È]H—HYˆÙ[XÝYØØ\™Y\ˆ[ÙHž[Ý\ˆX\›š[™È]ƒBˆYˆ›ÝZ\ÝZÙ\ÎƒBˆ™]\›ˆ
Bˆˆ‘^Ù[[ÛÜšÈÛˆ[Ý\ˆÝ]_HX\›š[™ÈÚXÚËˆ[ÝHÛÝ]™\žH[œÝÙ\ˆšYÚˆƒBˆ•ÈÙY\Z[[™ËÚÛÜÙHHÝ™]Ú\ÚÈ[™^Z[ˆÝÈ[ÝHÛÝ[ÚXÚÈ]È™\Ý[ˆƒBˆ
CBƒBˆžWÙ[Y[œÚ[ÛˆHY˜][XÝ
\Ý
CBˆ›ÜˆZ\ÝZÙH[ˆZ\ÝZÙ\ÎƒBˆžWÙ[Y[œÚ[Û–ÛZ\ÝZÙVÈ™[Y[œÚ[Ûˆ—WK˜\[™
Z\ÝZÙJCBˆÝZY[˜ÙHHÃBˆˆ“]	ÜÈ\›ˆHÛ[ŠZ\ÝZÙ\Ê_HZ\ÜÙY[œÝÙ\ˆƒBˆˆžÉÜÉÈYˆ[ŠZ\ÝZÙ\ÊHOHH[ÙH	ÉßH[ÈH\ÙY[™^Ý\›ÜˆÝ]_KˆƒBˆCBˆ›Üˆ[Y[œÚ[Û‹][\È[ˆ\Ý
žWÙ[Y[œÚ[Û‹š][\Ê
JVÎŒ×NƒBˆX™[H[Y[œÚ[Û‹œ™\XÙJ—È‹ˆŠCBˆÝZY[˜ÙK˜\[™
Bˆˆ‘›ÜˆÛX™[K™]š\Ú]ˆÚ][\ÖÌVÉÙ^[˜][Û‰×_HƒBˆˆ•H[œÝÙ\ˆÈ™[Y[X™\ˆ\ÎˆÚ][\ÖÌVÉØÛÜœ™XÝ	×_HƒBˆ
CBˆ›ØÝ\ÈH™^
]\ŠžWÙ[Y[œÚ[ÛŠJCBˆ™[]YÝ\ÚÈH™^
Bˆ
\ÚÈ›Üˆ\ÚÈ[ˆ\ÚÜ×Ù›Ü—ØØ\™Y\ŠÙ[XÝYØØ\™Y\ŠHYˆ\ÚÖÈ™›ØÝ\È—HOH›ØÝ\ÊKBˆ›Û™KBˆ
CBˆYˆ™[]YÝ\ÚÎƒBˆÝZY[˜ÙK˜\[™
Bˆˆ‘›ÜˆHÚÜ›ÛÝË]\žH8 'Ü™[]YÝ\ÚÖÉÝ]I×_x 'H[™\ÙH]Èš[š\Ú[™HƒBˆˆ˜\È]šY[˜ÙHÙˆ[Ý\ˆX\›š[™ÎˆÜ™[]YÝ\ÚÖÉÙ[]™\˜X›I×_HƒBˆ
CBˆÝZY[˜ÙK˜\[™
Bˆ•žHH]Y\Ý[ÛœÈYØZ[ˆY\ˆ]˜XÝXÙNÈHZ\ÜÙY[œÝÙ\ˆÚÝÜÈÚ]ÈÛÜšÈÛ‹ƒBˆ››ÝH[Z]ÛˆÚ][ÝHØ[ˆX\›‹ˆƒBˆ
CBˆ™]\›ˆˆ‹š›Ú[ŠÝZY[˜ÙJCBƒBƒB™Yˆ\Ú×ÛY[Ü—Ü™\J\ÚËÙ[XÝYØØ\™Y\S›Û™JNƒBˆØ\™Y\—Ý]HHÙ[XÝYØØ\™Y\–È]H—HYˆÙ[XÝYØØ\™Y\ˆ[ÙHž[Ý\ˆØ\™Y\ˆ^Ü˜][ÛˆƒBˆÝ\ÈHˆ‹š›Ú[ŠBˆˆ”Ý\Ú[™^NˆÜÝ\Hˆ›Üˆ[™^Ý\[ˆ[[Y\˜]J\ÚÖÈœÝ\È—KÝ\LJCBˆ
CBˆ™]\›ˆ
Bˆˆ‘›Üˆ\ÈØØ\™Y\—Ý]_HXÝ]š]KÝ\Ú]Hš[š\Ú[™NˆÝ\ÚÖÉÙ[]™\˜X›I×_HƒBˆˆžÜÝ\ßHÙY\HÛÜšÈÛX[[™Ø]™HH˜Y\È]šY[˜ÙKˆYˆH\ÚÈ[›Û™\ÈHƒBˆœ™YÝ[]YÜˆ[™Ë[ÛˆXÝ]š]K\ÙH[ˆ\›ÜšX]H]X[YšYYÛÝ\˜ÙH[™Ý\\š\Ú[Û‹ˆƒBˆ’YˆÛ™HÝ\™Y[È[˜ÛX\‹\ÚÈYHX›Ý]]Ý\[™ÙHØ[ˆœ™XZÈ]ÝÛˆ\\‹ˆƒBˆ
CB