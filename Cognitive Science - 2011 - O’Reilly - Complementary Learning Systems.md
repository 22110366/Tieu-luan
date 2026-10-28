@® Check for updates updates COGNITIVE SCIENCE S 



<!-- Start of picture text -->
@® Check for updates updates<br><!-- End of picture text -->



<!-- Start of picture text -->
COGNITIVE SCIENCE S<br><!-- End of picture text -->

R. C. O’Reilly et al. ⁄ Cognitive Science 38 (2014) 

## 1230 

earlier learning, was taken by some as an indication that the PDP framework was fatally flawed (McCloskey & Cohen, 1989). MMO95 argued instead that catastrophic interference is an inevitable consequence of systems that employ highly overlapping distributed representations, and furthermore that such systems have a number of highly desirable properties (e.g., the ability to perform generalization and inference; Hinton, McClelland, & Rumelhart, 1986; McClelland & Rumelhart, 1986). Many of these fundamental issues can be addressed by employing a structurally distinct system with complementary learning properties: sparse, non-overlapping representations that are highly robust to interference from subsequent learning. Such a sparse system by itself would be like an autistic savant: good at memorization but unable to perform everyday inferences (McClelland, 2000). But when paired with the complementary highly overlapping system, a much more versatile overall system can be achieved. This core CLS insight, founded in clear, principled understanding of neuron-like processing dynamics at a very general level, proved capable of accounting for a wide range of extant biological, neuropsychological, and behavioral data. 

For example, it had long been known that the hippocampus plays a critical role in episodic memory, but the CLS framework provides a clear and compelling explanation for why such a system is necessary, and what its distinctive properties should be relative to the complementary neocortical learning system. One of the most intriguing contributions of the approach was an explanation for the observation that the hippocampus can replay individual memories back to the neocortex. This achieves an interleaving of learning experiences, which PDP models showed is capable of eliminating catastrophic interference. This abstract principle of learning made the concrete and seemingly counter-intuitive prediction that older memories should be relatively spared with hippocampal damage, because they will have had time to be consolidated through interleaved replay into the distributed neocortical system. Strikingly, retrograde memory gradients from a variety of species appeared to support this prediction, with the further nuance that longer lived species have longer such gradients (with those in humans spanning even for decades). However, this data and its interpretation remain among the most controversial aspects of the CLS framework (Nadel & Moscovitch, 1997; Winocur, Moscovitch, & Bontempi, 2010), as we discuss later. 

The main contribution of the MMO95 paper is that it brought together so many different strands under a clear, principled framework. None of the individual pieces themselves were particularly novel, and the core ideas of hippocampal pattern separation versus cortical statistical learning (and even a simple form of hippocampal replay at night) had been articulated as far back as Marr (1972), and considerably developed by McNaughton and Morris (1987), Rolls (1989), but the whole package was greater than the sum of its parts. Unbeknownst to us at the time, Sherry and Schacter (1987) had advanced a very similar idea based on functional tradeoffs leading to an evolutionary pressure to develop multiple memory systems. At a personal level, the ideas behind the MMO95 paper were stimulated by a sabbatical visit by Jay McClelland to Bruce McNaughton’s laboratory, combined with Randy O’Reilly’s arrival as a new graduate student in Jay’s laboratory, with a strong interest in more biologically oriented applications of neural network models. An extensive mathematically oriented investigation of hippocampal encoding and retrieval dynamics (O’Reilly & McClelland, 1994) was another early product of this line of work. 

R. C. O’Reilly et al. ⁄ Cognitive Science 38 (2014) 

1231 

In the 15 years since the publication of MMO95, there has been a huge volume of work examining the functional properties of the hippocampal and neocortical learning systems, and the core principles of the CLS approach seem to have held up well overall. In the remaining sections, we first describe the basic function of the hippocampal system in the CLS framework, including recent data supporting it, then summarize some of the most relevant developments, followed by a brief summary of some recent advances in CLS-based computational modeling. 

# 1. Hippocampal encoding and retrieval 

There is broad theoretical agreement about the basic outlines for how the anatomy of the hippocampus and surrounding cortical areas support memory encoding and retrieval, and solid empirical data supporting these basic elements (Fig. 1). The hippocampus sits at the top of a hierarchy of brain areas, so that it can integrate information from all over cortex to form a conjunctive representation of an episode or event. The perirhinal cortex funnels information from the ventral visual stream in inferior temporal cortex (representing object category and identity information) into the hippocampus, while the parahippocampal cortex funnels more dorsal pathway spatial information. These inputs converge into the medial entorhinal cortex (EC), which then gives rise to the perforant path projection into the dentate gyrus (DG), CA3, and CA1 of the hippocampus proper. 

As shown in Fig. 1, the flow of information to be encoded in the hippocampus culminates in the activation of neurons in areas CA3 and CA1, and memory encoding amounts to 



















Fig. 1. Hippocampal memory formation, showing how information is encoded and retrieved. The critical learning takes place in the CA3 Schaffer collateral projections that interconnect CA3 neurons with themselves, and in the projections between the CA3 and the CA1. CA3 and CA1 represent the highest levels of encoding in the system (where the blue arrows end), and memory encoding amounts to strengthening the associations between the active neurons within these regions, while memory retrieval involves pattern completion within CA3 driving reactivation of the associated CA1 pattern, which then feeds back down to reactivate the original activity patterns throughout the cortex. IT, inferior temporal. 

R. C. O’Reilly et al. ⁄ Cognitive Science 38 (2014) 

## 1232 

strengthening the associations between active neurons in these areas. Memory retrieval occurs when a cue triggers completion of the original CA3 activity pattern (i.e., pattern completion), which in turn drives CA1 (via the strengthened associations), and results in a cascade of activation that reactivates the original activity patterns throughout cortex. 

The system avoids interference from new learning by the process of pattern separation, due especially to the DG. Because the DG has very sparse levels of activity (few neurons active at any given time), it provides an exceptional degree of pattern separation to encode new information while avoiding interference with existing memories. This relationship between sparseness and pattern separation was originally articulated by Marr (1972) and analyzed extensively in O’Reilly and McClelland (1994). Considerable recent data acquired using a variety of techniques (including multi-unit recordings in rats and high-resolution fMRI in humans) supports this pattern-separation theory (Bakker, Kirwan, Miller, & Stark, 2008; Clelland et al., 2009; Gilbert, Kesner, & Lee, 2001; Leutgeb, Leutgeb, Moser, & Moser, 2007; McHugh et al., 2007). Area CA3 has less sparse activity levels, but its representations are still highly non-overlapping due to the impact of the DG. An elegant genetic knock-out study in mice shows that CA3 is required for episodic memory learning (Nakashiba, Young, McHugh, Buhl, & Tonegawa, 2008), with a similar study also showing the crucial role of DG (McHugh et al., 2007). 

The above account provides a clear unique role for every area in the system, except for area CA1—what is the unique role of CA1? This question often goes underappreciated. In the original CLS work, including McClelland and Goddard (1997), we theorized that CA1 is critical for developing a sparse, invertible mapping. This means that activity patterns produced by incoming cortical activity during encoding are capable of re-creating those same cortical activity patterns during retrieval. The critical point that many researchers fail to appreciate about this function of the CA1 is that without it, the problem of catastrophic interference would remain, regardless of how effective the pattern separation is within the CA3. To see why, consider what would happen if CA3 projected directly back into EC. Because the CA3 pattern is highly pattern separated and thus unrelated to anything else the system has seen before, the EC neurons would need to rapidly learn to associate this novel CA3 pattern with the current activity pattern, reflecting the cortical inputs. However, because the EC has high levels of overall activity, the same EC neurons are involved in a large number of different memories. Thus, when a new memory is encoded, the synaptic changes required to learn the associated novel CA3 pattern would have a reasonable chance of interfering with a previously encoded memory. In contrast, because the CA1 has a relatively sparse level of activity, its neurons participate in comparatively fewer overall memories, and thus engender significantly less interference. 

Although the CA1 invertible mapping may seem like a relatively trivial function, it turns out that this kind of mapping actually takes significant amounts of learning to develop, especially to establish a representational system that can apply to novel input patterns. Meeting this challenge requires a combinatorial or componential code, where novel input patterns can be represented as a recombination of existing representational elements (e.g., O’Reilly, 2001). In our existing computational models we typically just establish this code in advance, through the design and pretraining of the model. A long-standing, still unsatisfied, goal is to 

R. C. O’Reilly et al. ⁄ Cognitive Science 38 (2014) 

1233 

develop a more realistic understanding of how this representation gets established in the real system. Recent developments discussed in the final section below suggest a potentially promising avenue. 

# 2. Characterizing hippocampal representations: Conjunctive versus elemental 

A central claim of the CLS framework is that the hippocampus encodes information in a qualitatively different way than the neocortex. Specifically, to minimize interference, the hippocampus must keep representations highly separated from each other, so that different neurons participate in encoding memories of even similar events or places. This can be achieved through very sparse levels of activation (e.g., 0.05% in the DG of the hippocampus, compared to roughly 15% in the cortex)—this was Marr’s original insight into what was special about the hippocampus (Marr, 1972). So what exactly are the implications of these sparse, pattern-separated representations? 

Sutherland and Rudy (1989) established a clear connection between theoretical ideas about hippocampal representations and specific behavioral tasks in rats that could be used to test these ideas. For example, a task that required learning to associate a different outcome to the conjunction of two stimuli (A and B) from each stimulus independently (i.e., an elemental representation) should depend critically on the hippocampus. However, it turned out that this simple story did not hold up in the data (Rudy & Sutherland, 1996), and a more nuanced account was needed (O’Reilly & Rudy, 2001). This new account preserved the essential idea that hippocampal representations should be conjunctive in nature, but it also recognized that neocortical learning systems were sufficiently flexible as to learn conjunctive codes too, when specifically forced to do so via task contingencies. Thus, the key prediction of this account is that rapid, incidental conjunctive learning is the truly unique province of the hippocampus. The paradigmatic example of this in rats is the context preexposure effect in fear conditioning, where briefly exposing a rat to the context in which it will subsequently be shocked leads to a substantial elevation in measured fear conditioning compared to non-preexposed controls. Indeed, the data show that rats rapidly and automatically form hippocampally mediated encodings of novel environments (Rudy & O’Reilly, 1999). 

# 3. Complementary contributions to human recognition memory 

One of the most important applications of the CLS approach has been in the domain of human recognition memory, where the issue of recollection versus familiarity contributions has had a long and controversial history. Norman and O’Reilly (2003) demonstrated that a computational model with hippocampal and cortical components could account for a range of relevant phenomena in this domain, and that the hippocampal system accorded well with the general characterizations in the literature of recollection, while the cortical system was a good match for familiarity. In particular dual process models of recognition memory 

## 1234 

## R. C. O’Reilly et al. ⁄ Cognitive Science 38 (2014) 

(Yonelinas, 2002) posit that recollection is a process that involves the explicit recall of the studied item (typically along with associated episodic context), and when this occurs, people can respond ‘‘old’’ to a probe item with a high level of confidence. In contrast, the familiarity process is driven by some kind of global match between the probe and stored memory items, which results in a much more graded, continuous memory signal that is typically not accompanied by the explicit recall of specific content information. 

The conjunctive, pattern-separated nature of hippocampal representations is consistent with the episodic nature of recollection, with pattern separation (and other features of the hippocampal system; Norman & O’Reilly, 2003) making it unlikely that recollective memory will be invalid (i.e., such memories are deserving of high confidence). In contrast, the overlapping distributed representations in the cortex naturally compute something like a global-match familiarity signal, which produces continuous levels of a recognition signal, and does not yield the recall of specific episodic details. 

Ken Norman has published a recent review on how the CLS model of recognition memory has held up over the years (Norman, 2010), so we would not dwell on this topic much here. However, a few key points from the articles contained in the associated special issue of the journal Hippocampus (Voss & Paller, 2010) struck us as particularly salient: 

- There appears to be widespread agreement across a range of authors on the qualitative properties of the hippocampal memory system, which align well with the characterization provided by the CLS framework. That is, everyone seems to agree that it supports conjunctive pattern-separated representations that encode information in a more contextualized, episodic manner. 

- There is general agreement that the surrounding cortical areas (e.g., perirhinal cortex) support less of this kind of conjunctive pattern-separated encoding; however, the best way of characterizing the nature of the differences between the hippocampus proper versus surrounding cortical areas remains in contention, and it is unclear if relevant data exist to decide definitively among the alternatives. Some authors emphasize a more qualitative difference (Yonelinas, Aly, Wang, & Koen, 2010), while others focus on a more quantitative difference (Cowell, Bussey, & Saksida, 2010; Shimamura, 2010; Wixted, Mickes, & Squire, 2010). The CLS model makes a clear prediction based on the unique anatomical features of the hippocampal system that give rise to its pattern-separation properties (O’Reilly & McClelland, 1994)—the hippocampus is significantly more conjunctive and driven toward pattern separation than surrounding cortical areas. However, as Norman (2010) emphasizes, the CLS model does predict that these distinctions will be reduced or eliminated if the memories are highly overlapping, such that they overwhelm even the hippocampal patternseparation system. This is consistent with available data (e.g., Barense et al., 2005; Elfman, Parks, & Yonelinas, 2008; Yotsumoto, Kahana, Wilson, & Sekuler, 2007). Thus, as is often the case, simple verbal labels fail to capture the subtlety of the underlying neural mechanisms. Perhaps further progress can be obtained by developing clear contrasting predictions from different implemented models, and testing those empirically. 

1235 

R. C. O’Reilly et al. ⁄ Cognitive Science 38 (2014) 

- The hierarchical relational binding theory (hRBT) of Shimamura and Wickens (2009) provides a conceptually unified abstract framework that bridges the quantitative versus qualitative divide. It does so by proposing a consistent process (relational binding) for all areas of medial temporal lobe (MTL), which nevertheless results in hippocampus being somewhat special by virtue of being at the top of the hierarchy. Furthermore, multiple stages of relational binding in their model produce non-linear effects, such that higher areas tend to be much more sensitive to bindings than lower areas. Shimamura (2010) argues that hRBT maps onto the CLS model, and we generally agree, in the sense that it is a more abstract, process-based model that exhibits similar overall behavior to the CLS model. But although familiarity is well described by standard (Gaussian) signal-detection theory (Hintzman, 1988; Yonelinas, Dobbins, Szymanski, Dhaliwal, & King, 1997), one of the major points of the Norman and O’Reilly (2003) paper was that abstract models that are constrained largely by their ability to fit such data may be degenerate (there are many such models that will fit the data equally well). In contrast, by incorporating biological data at multiple levels of analysis, in addition to fitting signal-detection curves, the CLS model may provide a more constrained and satisfying overall theory. 

# 4. Consolidation of hippocampal memories in cortex 

One of the most compelling ideas explored in MMO95 was that the hippocampus trains the cortex by replaying memories, giving the slower learning cortex a chance to integrate newer memories without overwriting the older ones. One of the signature indicators of such a consolidation process is the presence of retrograde memory gradients, where recent memories are actually more impaired by hippocampal damage than more remote ones (contrary to the typical forgetting function). Considerable work has been done in this area in the last 15 years, but the evidence is perhaps less clear now than it seemed to be back in 1995. 

A full and insightful review of the current status of this literature is provided by Winocur et al. (2010), along with a welcome clarification of the critical issues in this domain. Winocur et al. (2010) end up converging on a view of consolidation that is actually quite close to that originally envisioned in MMO95, although unfortunately that original article did not state these key ideas with the precision and clarity that Winocur et al. (2010) achieve with their transformation model of consolidation. Specifically, the nature of the memories that become consolidated in neocortex is significantly different from those that were originally encoded by the hippocampus, by virtue of the complementary nature of these memory systems. Whereas the hippocampus encodes a crisp, contextualized, episodic memory, the neocortex extracts a highly semanticized, generalized ‘‘gist’’ representation that integrates over many different episodes. This difference is exactly as expected from the CLS framework. Winocur et al. (2010) also argue that the original episodic memory remains in the hippocampus for as long as the memory can be considered to be retained at all. In other words, there is not a literal ‘‘transfer’’ of information out of the hippocampus to the cortex, 

## 1236 

## R. C. O’Reilly et al. ⁄ Cognitive Science 38 (2014) 

but rather the cortex learns its own, more distributed, version of what the hippocampus had originally encoded. This new cortical representation captures a similarity structure that was not initially present in the hippocampal representation, and it allows for a generalization of the memory trace to other similar cortical representations. Although the original MMO95 paper adopted a more transient view of hippocampal memory, based largely on data that are now much less certain, there is nothing in the basic CLS framework that requires it to be transient—the model is essentially agnostic about this issue. Finally, Winocur et al. (2010) emphasize that there is a dynamic interplay between hippocampal and neocortical memory systems, such that one or the other may be dominant depending on the circumstances. We take up this issue of dynamic interplay in the next section, describing very recent CLS modeling work. 

Some of the most controversial data in the consolidation domain concern the retrograde gradients, which are found in some cases but not others (see Sutherland, O’Brien, & Lehmann, 2008 for a review). Sutherland et al. (2008) present comprehensive, well-controlled data from fear conditioning in rats, which has been a widely used paradigm to explore the consolidation hypothesis (and rats represent a simpler, more reliable system to study than primates, including humans). Their data are inconsistent with both standard consolidation theory (which predicts the retrograde gradients), and an important alternative theory proposed by Nadel and Moscovitch (1997), which posits that multiple traces of a given original memory are encoded in the hippocampus, with new traces encoded as that episodic memory is reactivated. This multiple trace theory (MTT) predicts that the size of the hippocampal lesion will determine the extent of the retrograde gradient, with more of a gradient for smaller lesions (because more traces will remain intact), but Sutherland et al. (2008) found no such effect (gradients were flat for all lesion sizes, with just a main effect of better memory overall for smaller lesions). Furthermore, other data taken to support MTT are equally consistent with the transformation view described above; for example, Viard et al. (2010) show that the hippocampus plays a key role in memories throughout the life span but also that it does so in rich interaction with other cortical areas. 

# 4.1. Neuronal replay 

Another very active area of work in the consolidation domain focuses on one of the primary mechanisms thought to underlie the ability of the hippocampus to teach the cortex: the nightly replay of memories learned during the day (see Fig. 2). There have been a number of papers that demonstrate this kind of hippocampal replay dynamic by showing that the statistics of neural coactivity during sleep recapitulate that evident during an earlier learning activity. For example, Wilson and McNaughton (1994) reported that rats in slow-wave sleep (SWS) repeat daytime hippocampal place cell activity patterns. Stickgold (2005) cites similar procedural memory consolidation in humans, and Susanne and Jan (2010) provide a review of declarative memory consolidation in humans. 

A leading theory for how this hippocampal replay works involves the phenomenon of sharp waves during sleep or quiet waking (Euston & McNaughton, 2006; Karlsson & Frank, 2009; Lee & Wilson, 2002; Nadasdy, Hirase, Czurko, Csicsvari, & Buzsaki, 1999), where 



<!-- Start of picture text -->
R. C. O’Reilly et al. ⁄ Cognitive Science 38 (2014) 1237<br><!-- End of picture text -->



Fig. 2. The hippocampus is thought to play a central role in information transfer during wake ⁄ sleep cycles for memory consolidation. Information from the neocortex flows into the hippocampus during waking periods, out from the hippocampus and targeting neocortex during SWS, and back into the hippocampus from the neocortex during REM. REM, rapid eye movement; SWS, slow-wave sleep. 

sequences of events that might have stretched for seconds during wakefulness are compressed into a matter of a few tens of milliseconds (a notion nicely captured in the recent movie Inception). There is converging neurophysiological evidence supporting this theory. For example, sharp waves were shown to emanate from the CA1 region in the primate hippocampus, more frequently during sleep, with similarities to rat and human EEG data (Skaggs et al., 2007). Learning induces both greater frequency and magnitude of sharpwave complexes during postlearning SWS in an odor-reward association task in rats (Eschenko, Ramadan, Molle, Born, & Sara, 2008) and other tasks (Peyrache, Khamassi, Benchenane, Wiener, & Battaglia, 2009). Sharp waves in hippocampus, sleep spindles in neocortex, and spiking activity in both are correlated during SWS (Ji & Wilson, 2007; Qin, McNaughton, Skaggs, & Barnes, 1997). Their co-occurrence may be indicative of consolidation in neocortex for memories initially encoded in the hippocampus (Siapas & Wilson, 1998). However, although these correlated activations are statistically significant, they are also rather weak in overall magnitude. For example, in Ji and Wilson (2007), only nine instances of coordinated cortical and hippocampal activations were observed, out of 366 (cortex), and 121 (hippocampus) significant replay events total. Furthermore, these significant replay events themselves were relatively rare, with 5,808 (cortex) and 1,555 (hippocampus) total candidate events (where such candidate events reflect a selected subset of the full set of events, meeting various minimal criteria). Thus, it remains unclear how much actual consolidation this level of actual replay could support. 

Despite these concerns in the correlational data, tests of a more causal nature seem to indicate an important role for SWS and sharp waves in particular. For example, Girardeau, Benchenane, Wiener, Buzsaki, and Zugaro (2009) interfered with sharp-wave activity by stimulating in rat hippocampus at the onset of these waves, and produced degraded performance in a radial maze task, relative to a yoked control with the same stimulation not tied to sharp-wave onset. Furthermore, subsequent memory performance in humans has been shown to be related to hippocampal replay (Peigneux et al., 2004; Rasch & Born, 2007), as well as hippocampal coordination with cortex (Tambini, Ketz, & Davachi, 2010). 

## 1238 

## R. C. O’Reilly et al. ⁄ Cognitive Science 38 (2014) 

A CLS-based model of memory reactivation during sleep was presented by Norman, Newman, and Perotte (2005). This model highlighted the replay of recent experiences during SWS as described above, but it additionally focused on the replay of already welllearned patterns of activity during rapid eye movement (REM) sleep as a means for reduced forgetting. This mechanism is generally compatible with the transformation model of consolidation described above. Mechanistically, this model depends on oscillatory learning triggered by the theta rhythm, which strengthens weak memories and weakens conflicting ones. During one phase of learning, the inhibition is lower, allowing neural units from potentially competing memory traces to become active—these units have their synaptic weights reduced. During another phase, inhibition is higher, which causes neurons that should be active to turn off—these units have their synaptic weights increased. This oscillation of inhibition effectively re-encodes memories to reduce interference from overlap, complementary to how the hippocampus reduces interference through its architecture. 

Similarly, memory protection in the hippocampus may occur during REM sleep. Studies have implicated that the information flow is directed from neocortical areas to the hippocampus during REM, where a complementary process to SWS for consolidating hippocampal memory may be at play (Buzsaki, 2002; Louie & Wilson, 2001; Wilson & McNaughton, 1994). Moreover, it has been proposed that the endogenous activity of CA3 units equalizes the strengths of existing memories relative to newly added ones (Norman et al., 2005; Robins & McCallum, 1999). Indeed, neocortically and endogenously driven replay, to and within the hippocampus, may act together for the consolidation of newer memories and the protection of old ones. 

# 5. Dynamics in CLS models 

There is an important conundrum stemming from the idea that the hippocampus is continuously and automatically encoding new episodic memories: When does it ever get a chance to recall old information? More generally, there is a fundamental issue in switching between encoding and recall modes of operation. In the early work associated with the CLS model, we found that various parameters of the anatomy and physiology of the hippocampal formation are well suited for optimizing a tradeoff between encoding (which benefits from maximal pattern separation) and recall (which benefits from maximal pattern completion) (O’Reilly & McClelland, 1994). Because pattern separation and pattern completion pull the system in opposite directions, parameters of the system that optimize one will impair the other, and vice-versa. Thus, some kind of compromise needs to be struck, and the specific features of the hippocampal circuitry appear to strike a particularly good compromise. For example, Hebbian synaptic modification (LTP) facilitates completion but reduces separation, unless the strength of synapses from inactive presynaptic units to postsynaptic units is reduced (LTD). Also, multiple layers, as in EG to DG to CA3, allow the compounding of pattern separation, but not pattern completion (O’Reilly & McClelland, 1994). 

Going beyond the structural properties of the hippocampus, Hasselmo and colleagues have explored various ways in which the hippocampal system could dynamically switch 

R. C. O’Reilly et al. ⁄ Cognitive Science 38 (2014) 

1239 

between encoding and retrieval modes (Hasselmo, 1999; Hasselmo, Bodelon, & Wyble, 2002; Hasselmo, Schnell, & Barkai, 1995; Molyneaux & Hasselmo, 2002; Wyble, Linster, & Hasselmo, 2000). These ideas involve a dynamic modulation of the strength of one or more pathways in the system, and the specifics of the different proposals vary in the locus and agent of this modulation. Recent work on the CLS model has led us to adopt (with some modifications) the version of dynamic modulation that depends on differential phase relationships within the theta cycle (4–8 Hz) (Hasselmo et al., 2002). In Hasselmo’s proposal (Fig. 3), the EC has a strong influence at the phase of the theta rhythm when the CA3 has a weak influence. This corresponds to encoding, because it allows input information represented in the EC to strongly influence CA3 and CA1, without the confounding influence of CA3 pattern completion and subsequent activation of CA1, which are associated with recall. In the opposite phase of theta, the opposite dynamic holds, such that a strong CA3 dominates over a weak EC, and the system is much more likely to recall than encode. This thetaphase model has been tested and supported in several experiments (Colgin et al., 2009; Manns, Zilli, Ong, Hasselmo, & Eichenbaum, 2007; Rizzuto et al., 2003). Perhaps the most important feature of the Hasselmo theta-phase model is that it oscillates between encoding and retrieval constantly (a few times per second), which contrasts with the prevalent notion that the system switches relatively infrequently, and in a strategic, controlled manner between encoding and recall modes. 

Within the context of the Leabra model of biologically plausible learning (O’Reilly, 1998; O’Reilly & Munakata, 2000), which is used to implement the CLS models, this rapid switching suggests a possible augmentation to the hippocampal architectural strengths already in place: The hippocampus could be leveraging these theta-phase dynamics to perform error-driven learning. Specifically, the system is constantly attempting to recall information relevant to the current situation, and then learning based on the encoding phase 



Fig. 3. Hasselmo’s proposal for theta-phase modulation of hippocampal encoding versus retrieval. LTD, long-term depression; LTP, long-term potentiation. 







<!-- Start of picture text -->
a. Neocortex only b. Neocortex only c. Hippocampusonly d. Integrated Network<br>= AB& AC learned concurrently * Slower, integrative learning * Fast, pattern separated learning * Fastest learning<br>* AC overwrites AB «= AC interferes less withAB * AC interferes least with AB<br><!-- End of picture text -->

R. C. O’Reilly et al. ⁄ Cognitive Science 38 (2014) 

1243 

tests of the idea that it provides a sparse invertible encoding of the EC would be an exciting development. However, exactly how to design and conduct those tests would require considerable more thought, with specific simulation tests conducted to explicate the predictions of our model. Similarly, a better understanding of the functional roles of the subiculum is needed—it likely plays a similar role as CA1 but also interfaces with important subcortical structures and plays a more ‘‘limbic’’ role (O’Mara, Sanchez-Vives, Brotons-Mas, & O’Hare, 2009). 

Perhaps the most pressing issues for future research lie outside the hippocampus proper, involving instead the interactions with other brain areas. For example, to what extent, and how, does hippocampal encoding and recall support the kind of working memory and executive functions that are commonly attributed to the prefrontal cortex (PFC)? Recent data suggest that cognitive control can frequently be applied in a reactive fashion that requires recall of prior task context, instead of sustained active maintenance (subserved by the PFC), which produces a more proactive control dynamic (Braver et al., 2001; Chatham, Frank, & Munakata, 2009; Reynolds, Braver, Brown, & van der Stigchel, 2006). The rapid encoding and retrieval functions of the hippocampus provide a natural fit for this reactive control ability, but more research is needed on this link (Hasselmo & Stern, 2006). The PFC also plays a strong role in directing the encoding and retrieval of information in the hippocampus (Blumenfeld & Ranganath, 2007)—understanding this interaction in greater detail is an important topic of future research. One intriguing idea is that the PFC may modulate theta-phase dynamics (discussed above) to influence hippocampal encoding versus retrieval—some suggestive evidence is consistent with this idea (Jones & Wilson, 2005), but more of this difficult work recording simultaneously in PFC and hippocampus needs to be done. 

The other major domain of cortical interactions involves the hippocampus and posterior cortical areas, which have been explored more extensively in the context of consolidation (reviewed above), and other domain-specific memory phenomena (e.g., spatial maps and grid cells; Hafting, Fyhn, Molden, Moser, & Moser, 2005; Hafting, Fyhn, Bonnevie, Moser, & Moser, 2008; and the role of the perirhinal cortex relative to other cortical areas in memory and object recognition; Winters, Saksida, & Bussey, 2008; Cowell et al., 2010). The new simulation work described above highlights more general forms of potential synergistic interactions between hippocampus and posterior neocortex, which could potentially be tested empirically. One suggestive idea is that the hippocampal theta-phase modulation for error-driven learning might play a role in supporting error-driven learning in the neocortex as well. This might provide an interesting new wrinkle in the consolidation story, to the extent that such a dynamic plays out during sleep as well. 

Another example of hippocampal ⁄ cortical synergy comes from a recent model by Kumaran and McClelland (2010) that shows how recurrent interactions between hippocampus and cortex can support various forms of generalization over specific exemplars (e.g., in the transitive inference task; Dusek & Eichenbaum, 1997—in a way that complements a learning-based dynamic within the CLS framework as explored in Frank, Rudy, and O’Reilly 2003). 

## 1244 

## R. C. O’Reilly et al. ⁄ Cognitive Science 38 (2014) 

# 7. Conclusions 

In conclusion, the CLS framework remains a vital, core theoretical framework for understanding how learning and memory are specialized in the brain. The central ideas from the MMO95 paper remain as relevant today as they were 15 years ago. Of course, considerable progress has been made, and many of these core ideas have been developed and refined over the years, but the essential framework remains remarkably intact. Stepping back from all the specifics of this area, one striking conclusion can be drawn from the success of this approach: The core ideas behind the CLS framework are based on very basic principles of learning in neuron-like processing systems as articulated in the PDP volumes—the predictive validity of these principles in explaining a wide and ever-expanding range of data strongly suggests that the brain can indeed be well described using the basic computational language of neural network models. Thus, in accord with the theme of this special issue, the PDP framework was indeed revolutionary in shaping how we think about cognition and neural processing, and it also has a remarkable ability to remain relevant for 25 years, and beyond. 

# Acknowledgments 

Supported by DARPA STO under Contract No. HR0011-10-C-0014 to HRL. Thanks to Ken Norman, Jay McClelland, and Tim Rodgers for valuable comments during manuscript review. 

# References 

Aisa, B., Mingus, B., & O’Reilly, R. (2008). The emergent neural modeling system. Neural Networks, 21(8), 1146–1152. 

Bakker, A., Kirwan, B. C., Miller, M., & Stark, C. E. (2008). Pattern separation in the human hippocampal CA3 and dentate gyrus. Science, 319(5870), 1640–1642. 

Barense, M. D., Bussey, T. J., Lee, A. C. H., Rogers, T. T., Davies, R. R., Saksida, L. M., Murray, E. A., & Graham, K. S. (2005). Functional specialization in the human medial temporal lobe. The Journal of Neuroscience, 25(44), 10239–10246. 

Barnes, J. M., & Underwood, B. J. (1960). Fate of first-list associations in transfer theory. Journal of Experimental Psychology, 58, 97–105. 

Blumenfeld, R. S., & Ranganath, C. (2007). Prefrontal cortex and long-term memory encoding: An integrative review of findings from neuropsychology and neuroimaging. The Neuroscientist, 13(3), 280–291. 

Braver, T. S., Barch, D. M., Keys, B. A., Carter, C. S., Cohen, J. D., Kaye, J. A., Janowsky, J. S., Taylor, S. F., Yesavage, J. A., Mumenthaler, M. S., Jagust, W. J., & Reed, B. R. (2001). Context processing in older adults: Evidence for a theory relating cognitive control to neurobiology in healthy aging. Journal of Experimental Psychology: General, 130, 746–763. 

Buzsaki, G. (2002). Theta oscillations in the hippocampus. Neuron, 33(3), 325–340. 

1245 

## R. C. O’Reilly et al. ⁄ Cognitive Science 38 (2014) 

- Chatham, C. H., Frank, M. J., & Munakata, Y. (2009). Pupillometric and behavioral markers of a developmental shift in the temporal dynamics of cognitive control. Proceedings of the National Academy of Sciences of the United States of America, 106(14), 5529–5533. 

- Clelland, C., Choi, M., Romberg, C., Clemenson, G., Fragniere, A., Tyers, P., Jessberger, S., Saksida, L., Barker, R., Gage, F., & Bussey, T. (2009). A functional role for adult hippocampal neurogenesis in spatial pattern separation. Science, 325, 210–213. 

- Colgin, L. L., Denninger, T., Fyhn, M., Hafting, T., Bonnevie, T., Jensen, O., Moser, M.-B., & Moser, E. I. (2009). Frequency of gamma oscillations routes flow of information in the hippocampus. Nature, 462(7271), 353–357. 

- Cowell, R. A., Bussey, T. J., & Saksida, L. M. (2010). Components of recognition memory: Dissociable cognitive processes or just differences in representational complexity? Hippocampus, 20, 1245–1262. 

- Dusek, J. A., & Eichenbaum, H. (1997). The hippocampus and memory for orderly stimulus relations. Proceedings of the National Academy of Sciences of the United States of America, 94, 7109–7114. 

- Elfman, K. W., Parks, C. M., & Yonelinas, A. P. (2008). Testing a neurocomputational model of recollection, familiarity, and source recognition. Journal of Experimental Psychology, 34(4), 752–768. 

- Eschenko, O., Ramadan, W., Molle, M., Born, J., & Sara, S. J. (2008). Sustained increase in hippocampal sharpwave ripple activity during slow-wave sleep after learning. Learning & Memory, 15(4), 222–228. 

- Euston, D. R., & McNaughton, B. L. (2006). Apparent encoding of sequential context in rat medial prefrontal cortex is accounted for by behavioral variability. The Journal of Neuroscience, 26(51), 13143–13155. 

- Frank, M. J., Rudy, J. W., & O’Reilly, R. C. (2003). Transitivity, flexibility, conjunctive representations and the hippocampus. II. A computational analysis. Hippocampus, 13, 341–354. 

- Gilbert, P. E., Kesner, R. P., & Lee, I. (2001). Dissociating hippocampal subregions: A double dissociation between dentate gyrus and CA1. Hippocampus, 11, 626–636. 

- Girardeau, G., Benchenane, K., Wiener, S. I., Buzsaki, G., & Zugaro, M. B. (2009). Selective suppression of hippocampal ripples impairs spatial memory. Nature Neuroscience, 12(10), 1222–1223. 

- Hafting, T., Fyhn, M., Bonnevie, T., Moser, M.-B., & Moser, E. I. (2008). Hippocampus-independent phase precession in entorhinal grid cells. Nature, 453(7199), 1248–1252. 

- Hafting, T., Fyhn, M., Molden, S., Moser, M.-B., & Moser, E. I. (2005). Microstructure of a spatial map in the entorhinal cortex. Nature, 436, 801–806. 

- Hasselmo, M. E. (1999). Neuromodulation: Acetylcholine and memory consolidation. Trends in Cognitive Sciences, 3(9), 351–359. 

- Hasselmo, M. E., Bodelon, C., & Wyble, B. P. (2002). A proposed function for hippocampal theta rhythm: Separate phases of encoding and retrieval enhance reversal of prior learning. Neural Computation, 14, 793–818. 

- Hasselmo, M. E., Schnell, E., & Barkai, E. (1995). Dynamics of learning and recall at excitatory recurrent synapses and cholinergic modulation in rat hippocampal region CA3. Journal of Neuroscience, 15(7 Pt 2), 5249–5262. 

- Hasselmo, M. E., & Stern, C. E. (2006). Mechanisms underlying working memory for novel information. Trends in Cognitive Sciences, 10(11), 487–493. 

- Hinton, G. E., McClelland, J. L., & Rumelhart, D. E. (1986). Distributed representations. In D. E. Rumelhart, J. L. McClelland, & P. R. Group (Eds.), Parallel distributed processing. Volume 1: Foundations (Chapter 3, pp. 77–109). Cambridge, MA: MIT Press. 

- Hintzman, D. L. (1988). Judgments of frequency and recognition memory in a multiple-trace memory model. Psychological Review, 95, 528–551. 

- Ji, D., & Wilson, M. A. (2007). Coordinated memory replay in the visual cortex and hippocampus during sleep. Nature Neuroscience, 10(1), 100–107. 

- Jones, M. W., & Wilson, M. A. (2005). Theta rhythms coordinate hippocampal-prefrontal interactions in a spatial memory task. PLoS Biology, 3, e402. 

- Karlsson, M. P., & Frank, L. M. (2009). Awake replay of remote experiences in the hippocampus. Nature Neuroscience, 12(7), 913–918. 

## 1246 

## R. C. O’Reilly et al. ⁄ Cognitive Science 38 (2014) 

Kumaran, D., & McClelland, J. (2010, November). Generalization through recurrence: An interactive model of 

the hippocampus. Poster presented at the Annual Meeting of the Society for Neuroscience, San Diego, CA. Lee, A. K., & Wilson, M. A. (2002). Memory of sequential experience in the hippocampus during slow wave sleep. Neuron, 36, 1183–1194. 

Leutgeb, J. K., Leutgeb, S., Moser, M., & Moser, E. (2007). Pattern separation in the dentate gyrus and CA3 of the hippocampus. Science, 315(5814), 961–966. 

Louie, K., & Wilson, M. (2001). Temporally structured replay of awake hippocampal ensemble activity during rapid eye movement sleep. Neuron, 29, 145–146. 

Manns, J. R., Zilli, E. A., Ong, K. C., Hasselmo, M. E., & Eichenbaum, H. (2007). Hippocampal CA1 spiking during encoding and retrieval: Relation to theta phase. Neurobiology of Learning and Memory, 87(1), 9–20. 

Marr, D. (1972). Simple memory: A theory for archicortex. Philosophical Transactions of the Royal Society of London Series B, Biological Sciences, 262, 23–81. 

McClelland, J. L. (2000). The basis of hyperspecificity in autism: A preliminary suggestion based on properties of neural nets. Journal of Autism and Developmental Disorders, 30, 497–502. 

- McClelland, J. L., & Goddard, N. H. (1997). Considerations arising from a complementary learning systems perspective on hippocampus and neocortex. Hippocampus, 6, 654–665. 

- McClelland, J. L., McNaughton, B. L., & O’Reilly, R. C. (1995). Why there are complementary learning systems in the hippocampus and neocortex: Insights from the successes and failures of connectionist models of learning and memory. Psychological Review, 102, 419–457. 

- McClelland, J. L., & Rumelhart, D. E. (1986). A distributed model of human learning and memory. In J. L. McClelland, D. E. Rumelhart, & P. R. Group (Eds.), Parallel distributed processing. Volume 2: Psychological and biological models (pp. 170–215). Cambridge, MA: MIT Press. 

- McCloskey, M., & Cohen, N. J. (1989). Catastrophic interference in connectionist networks: The sequential learning problem. In G. H. Bower (Ed.), The psychology of learning and motivation, vol. 24 (pp. 109–164). San Diego, CA: Academic Press. 

- McHugh, T. J., Jones, M. W., Quinn, J. J., Balthasar, N., Coppari, R., Elmquist, J. K., Lowell, B. B., Fanselow, M. S., Wilson, M. A., & Tonegawa, S. (2007). Dentate gyrus NMDA receptors mediate rapid pattern separation in the hippocampal network. Science, 317(5834), 94–99. 

- McNaughton, B. L., & Morris, R. G. M. (1987). Hippocampal synaptic enhancement and information storage within a distributed memory system. Trends in Neurosciences, 10(10), 408–415. 

- Molyneaux, B. J., & Hasselmo, M. E. (2002). Gabab presynaptic inhibition has an in vivo time constant sufficiently rapid to allow modulation at theta frequency. Journal of Neurophysiology, 87(3), 1196–1205. 

Nadasdy, Z., Hirase, H., Czurko, A., Csicsvari, J., & Buzsaki, G. (1999). Replay and time compression of recurring spike sequences in the hippocampus. The Journal of Neuroscience, 19(21), 9497–9507. 

- Nadel, L., & Moscovitch, M. (1997). Memory consolidation, retrograde amnesia and the hippocampal complex. Current Opinion in Neurobiology, 7, 217. 

- Nakashiba, T., Young, J. Z., McHugh, T. J., Buhl, D. L., & Tonegawa, S. (2008). Transgenic inhibition of synaptic transmission reveals role of CA3 output in hippocampal learning. Science, 319(5867), 1260–1264. 

- Norman, K. A. (2010). How hippocampus and cortex contribute to recognition memory: Revisiting the complementary learning systems model. Hippocampus, 20, 1217–1227. 

- Norman, K. A., Newman, E. L., & Detre, G. (2007). A neural network model of retrieval-induced forgetting. Psychological Review, 114(4), 887–953. 

- Norman, K. A., Newman, E., Detre, G., & Polyn, S. (2006). How inhibitory oscillations can train neural networks and punish competitors. Neural Computation, 18(7), 1577–610. 

- Norman, K. A., Newman, E. L., & Perotte, A. J. (2005). Methods for reducing interference in the complementary learning systems model: Oscillating inhibition and autonomous memory rehearsal. Neural Networks, 18(9), 1212–1228. 

- Norman, K. A., & O’Reilly, R. C. (2003). Modeling hippocampal and neocortical contributions to recognition memory: A complementary-learning-systems approach. Psychological Review, 110, 611–646. 

1247 

## R. C. O’Reilly et al. ⁄ Cognitive Science 38 (2014) 

- O’Mara, S. M., Sanchez-Vives, M. V., Brotons-Mas, J. R., & O’Hare, E. (2009). Roles for the subiculum in spatial information processing, memory, motivation and the temporal control of behaviour. Progress in Neuro-Psychopharmacology & Biological Psychiatry, 33, 782–790. 

- O’Reilly, R. C. (1996). Biologically plausible error-driven learning using local activation differences: The generalized recirculation algorithm. Neural Computation, 8(5), 895–938. 

- O’Reilly, R. C. (1998). Six principles for biologically-based computational models of cortical cognition. Trends in Cognitive Sciences, 2(11), 455–462. 

- O’Reilly, R. C. (2001). Generalization in interactive networks: The benefits of inhibitory competition and Hebbian learning. Neural Computation, 13, 1199–1242. 

- O’Reilly, R. C., & McClelland, J. L. (1994). Hippocampal conjunctive encoding, storage, and recall: Avoiding a tradeoff. Hippocampus, 4(6), 661–682. 

- O’Reilly, R. C., & Munakata, Y. (2000). Computational explorations in cognitive neuroscience: Understanding the mind by simulating the brain. Cambridge, MA: The MIT Press. 

- O’Reilly, R. C., & Rudy, J. W. (2001). Conjunctive representations in learning and memory: Principles of cortical and hippocampal function. Psychological Review, 108, 311–345. 

- Peigneux, P., Laureys, S., Fuchs, S., Collette, F., Perrin, F., Reggers, J., Phillips, C., Degueldre, C., Fiore, G., Aerts, J., Luxen, A., & Maquet, P. (2004). Are spatial memories strengthened in the human hippocampus during slow wave sleep? Neuron, 44, 535–545. 

- Peyrache, A., Khamassi, M., Benchenane, K., Wiener, S. I., & Battaglia, F. P. (2009). Replay of rule-learning related neural patterns in the prefrontal cortex during sleep. Nature Neuroscience, 12(7), 919–926. 

- Qin, Y. L., McNaughton, B. L., Skaggs, W. E., & Barnes, C. A. (1997). Memory reprocessing in corticocortical and hippocampocortical neuronal ensembles. Philosophical Transactions of the Royal Society of London Series B, Biological Sciences, 352(1360), 1525–1533. 

- Rasch, B., & Born, J. (2007). Maintaining memories by reactivation. Current Opinion in Neurobiology, 17(6), 698–703. 

- Reynolds, J. R., Braver, T. S., Brown, J. W., & van der Stigchel, S. (2006). Computational and neural mechanisms of task switching. Neurocomputing, 69, 1332–1336. 

- Rizzuto, D. S., Madsen, J. R., Bromfield, E. B., Schulze-Bonhage, A., Seelig, D., Aschenbrenner-Scheibe, R., & Kahana, M. J. (2003). Reset of human neocortical oscillations during a working memory task. Proceedings of the National Academy of Sciences of the United States of America, 100, 7931–7936. 

- Robins, A., & McCallum, S. (1999). The consolidation of learning during sleep: Comparing the pseudorehearsal and unlearning accounts. Neural Networks, 12(7–8), 1191–1206. 

- Rolls, E. T. (1989). Functions of neuronal networks in the hippocampus and neocortex in memory. In J. H. Byrne & W. O. Berry (Eds.), Neural models of plasticity: Experimental and theoretical approaches (pp. 240–265). San Diego, CA: Academic Press. 

- Rudy, J. W., & O’Reilly, R. C. (1999). Contextual fear conditioning, conjunctive representations, pattern completion, and the hippocampus. Behavioral Neuroscience, 113, 867–880. 

- Rudy, J. W., & Sutherland, R. J. (1996). Configural association theory and the hippocampal formation: An appraisal and reconfiguration. Hippocampus, 5, 375–389. 

- Sherry, D. F., & Schacter, D. L. (1987). The evolution of multiple memory systems. Psychological Review, 94(4), 439–454. 

- Shimamura, A. P. (2010). Hierarchical relational binding in the medial temporal lobe: The strong get stronger. Hippocampus, 20, 1206–1216. 

- Shimamura, A. P., & Wickens, T. D. (2009). Superadditive memory strength for item and source recognition: The role of hierarchical relational binding in the medial temporal lobe. Psychological Review, 116(1), 1–19. 

- Siapas, A., & Wilson, M. (1998). Coordinated interactions between hippocampal ripples and cortical spindles during slow-wave sleep. Neuron, 21(21), 1123–1128. 

- Skaggs, W. E., McNaughton, B. L., Permenter, M., Archibeque, M., Vogt, J., Amaral, D. G., & Barnes, C. A. (2007). EEG sharp waves and sparse ensemble unit activity in the macaque hippocampus. Journal of Neurophysiology, 98(2), 898–910. 

## 1248 

## R. C. O’Reilly et al. ⁄ Cognitive Science 38 (2014) 

- Stickgold, R. (2005). Sleep-dependent memory consolidation. Nature, 437, 1272–1278. 

- Susanne, D., & Jan, B. (2010). The memory function of sleep. Nature Reviews, 11(2), 114–126. 

- Sutherland, R. J., O’Brien, J., & Lehmann, H. (2008). Absence of systems consolidation of fear memories after dorsal, ventral, or complete hippocampal damage. Hippocampus, 18(7), 710–718. 

- Sutherland, R. J., & Rudy, J. W. (1989). Configural association theory: The role of the hippocampal formation in learning, memory, and amnesia. Psychobiology, 17(2), 129–144. 

- Tambini, A., Ketz, N., & Davachi, L. (2010). Enhanced brain correlations during rest are related to memory for recent experiences. Neuron, 65(2), 280–290. 

- Viard, A., Lebreton, K., Chetelat, G., Desgranges, B., Landeau, B., Young, A., De La Sayette, V., Eustache, F., & Piolino, P. (2010). Patterns of hippocampal–neocortical interactions in the retrieval of episodic autobiographical memories across the entire life-span of aged adults. Hippocampus, 20(1), 153–165. 

- Voss, J. L., & Paller, K. A. (2010). Bridging divergent neural models of recognition memory: Introduction to the special issue and commentary on key issues. Hippocampus, 20(11), 1171–1177. 

- Wilson, M. A., & McNaughton, B. L. (1994). Reactivation of hippocampal ensemble memories during sleep. Science, 265, 676–678. 

- Winocur, G., Moscovitch, M., & Bontempi, B. (2010). Memory formation and long-term retention in humans and animals: Convergence towards a transformation account of hippocampal–neocortical interactions. Neuropsychologia, 48, 2339–2356. 

- Winters, B. D., Saksida, L. M., & Bussey, T. J. (2008). Object recognition memory: Neurobiological mechanisms of encoding, consolidation and retrieval. Neuroscience and Biobehavioral Reviews, 32, 1055–1070. 

- Wixted, J. T., Mickes, L., & Squire, L. R. (2010). Measuring recollection and familiarity in the medial temporal lobe. Hippocampus, 20, 1195–1205. 

- Wyble, B. P., Linster, C., & Hasselmo, M. E. (2000). Size of CA1-evoked synaptic potentials is related to theta rhythm phase in rat hippocampus. Journal of Neurophysiology, 83(4), 2138–2144. 

- Yonelinas, A. P. (2002). The nature of recollection and familiarity: A review of 30 years of research. Journal of Memory and Language, 46, 441–517. 

- Yonelinas, A. P., Aly, M., Wang, W.-C., & Koen, J. D. (2010). Recollection and familiarity: Examining controversial assumptions and new directions. Hippocampus, 20, 1178–1194. 

- Yonelinas, A. P., Dobbins, I., Szymanski, M. D., Dhaliwal, H. S., & King, L. (1997). Signal-detection, threshold, and dual-process models of recognition memory: Rocs and conscious recollection. Consciousness and Cognition, 5, 418–441. 

- Yotsumoto, Y., Kahana, M. J., Wilson, H. R., & Sekuler, R. (2007). Recognition memory for realistic synthetic faces. Memory and Cognition, 35(6), 1233–1244. 

