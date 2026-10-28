# **ScrapMem: A Bio-inspired Framework for On-device Personalized Agent Memory via Optical Forgetting** 

**Jiale Chang** 

Nanjing Agricultural University Nanjing, China changjiale@stu.njau.edu.cn 

**Yuxiang Ren**<sup>*</sup> Nanjing University Suzhou, China renyuxiang@nju.edu.cn 

## **Abstract** 

Long-term personalized memory for LLM agents is challenging on resource-limited edge devices due to high storage costs and multimodal complexity. To address this, we propose ScrapMem, a framework that integrates multimodal data into "Scrapbook Pages." ScrapMem introduces _Optical Forgetting_ , an optical compression mechanism that progressively reduces the resolution of older memories, lowering storage cost while suppressing low-value details. To maintain semantic consistency, we construct an Episodic Memory Graph (EM-Graph) that organizes key events into a causal-temporal structure. Extensive experiments on the multimodal ATM-Bench demonstrate that ScrapMem provides three advantages: (1) competitive performance, achieving a new state-of-theart with a 51.0% Joint@10 score; (2) storage efficiency, reducing memory usage by up to 93% via optical forgetting; and (3) higher recall, increasing Recall@10 to 70.3% through structured aggregation. ScrapMem offers a storageefficient framework for on-device long-term memory in multimodal LLM agents. 

## **1 Introduction** 

LLM-based intelligent agents are increasingly being deployed on edge devices to enable personalized, long-term interactions while preserving the privacy of user-specific data (Xu et al., 2024; Yu et al., 2024; Fu et al., 2025). This setting requires the agent to continuously integrate both static personal data (e.g., photos, emails, videos, and application records) and dynamic interaction traces (e.g., multi-turn dialogues) as memory inputs (Liu et al., 2025; Wu et al., 2024; Mei et al., 2026), so as to accumulate user-centric knowledge and support reasoning over distant historical experiences (Maharana et al., 2024; Park et al., 2023). However, the 

finite context window of current foundation models poses substantial challenges for multimodal memory integration and long-range reasoning, making an efficient external memory mechanism indispensable (Lewis et al., 2020; Lu et al., 2025; Lee et al., 2024). 

Existing LLM agent memory systems primarily follow two paradigms. The first is parametric memory augmentation, which internalizes knowledge into model weights through pre-training (Brown et al., 2020), fine-tuning (Zheng et al., 2024), or parameter-efficient adaptation such as LoRA (Bai et al., 2025; **?** ). The second is retrieval-augmented memory (Zhong et al., 2024), which encodes user memories as high-dimensional semantic vectors or organizes them into structured knowledge graphs for semantic retrieval and compositional reasoning (Borgeaud et al., 2022; Edge et al., 2024; Gutiérrez et al., 2024). 

Despite progress, current approaches remain limited for multimodal personalized memory. Parametric memory is prone to catastrophic forgetting and lacks interpretability (Luo et al., 2025). Retrievalbased methods struggle to align heterogeneous modalities such as text, vision, and speech within a unified semantic space, leading to weak performance on causal, temporal, and logical reasoning (BAI et al., 2025; Tan et al., 2024; Chen et al., 2026). Moreover, multimodal memory storage is highly inefficient, imposing prohibitive memory and inference overhead for resource-constrained edge devices (Zeng et al., 2025; Cai et al., 2024; Ye et al., 2025). 

As shown in Figure 1, recent advances in cognitive neuroscience, vision-language modeling, and optical character recognition suggest a potential direction for multimodal memory design (Bai et al., 2025b; Chen et al., 2024; McClelland et al., 1995). Inspired by the Complementary Learning Systems 

> * Corresponding author: renyuxiang@nju.edu.cn 



<!-- Start of picture text -->
Human Memory: Complementary Learning Systems (CLS)<br>The hippocampus rapidly binds experiences into episodic memory, while the neocortex<br>gradually consolidates them into structured long-term knowledge.<br>1. Hippocampus (Fast Learning) 2. Neocortex (Slow Learning)<br>Episodic Encoding Consolidation Knowledge Consolidation<br>(Sleeping)<br>ATA)Ky if,Saha ° V72—-2<br>(Sa)(Ly)Pru BO — wya ‘ Z EZwe,<br>Ss Integrate scenes, context ______., Structured, semantic<br>Hippocampus and cues (One-shot long-term knowledge eccostex<br>learning) (Stable & reusable)<br>Key Characteristics<br>captureFast encoding, details jw GradualCnetCees rani long-termRobust to forgetting, reasoning  support 3 Complementary& cooperative<br>Scrapbook Memory: A Bio-inspired Framework<br>Like a scrapbook, multimodal memories are bound into pages over time, and<br>gradually fade through optical forgetting while preserving core semantics.<br>1. Scrapbook Creation EM-Graph Consolidation<br><eeeeesConstructioni Compression(Time) A arerer=Opticalptical ForgettiForgettinga Bp<br>=> \\ i[vee Cf<br>q\ ei & tow1<br>Aggregate photos La Preserve key entities<br>EEC) ene and event structures<br>traces<br>Key Correspondence to CLS<br>Scrapbook Creation EM-graph Optical Forgetting Beren eel Praca<br>em Keepcore seman and Memory Urstng syne rating+ sow consolstion<br><!-- End of picture text -->

such as NextMem (Zhang et al., 2026) to alleviate forgetting. **Retrieval-based memory** stores interaction histories for similarity search, with representative systems including MemoryBank (Zhong et al., 2024) and Agentic Unlearning (Wang et al., 2026). **Structured and agentic memory** organizes knowledge via graphs or hierarchical controllers, including Generative Agents (Park et al., 2023), MemGPT (Packer et al., 2023), A-MEM (Xu et al., 2026), and AgenTEE (Abdollahi et al., 2026). Despite progress, these methods still face challenges in multimodal alignment, temporal reasoning, and on-device efficiency, which motivates our ScrapMem framework. 

### **2.2 Visual Memory Agents Based on OCR and VLM** 

Recent studies explore visual memory as an alternative to token-based storage, leveraging VisionLanguage Models (VLMs) and Optical Character Recognition (OCR) to encode lengthy textual histories into compact image representations. These methods exploit the high information density of visual tokens, enabling substantial reductions in context length and storage costs (Wei et al., 2025). 

Representative systems include **AgentOCR** (Feng et al., 2026), which performs segment-level optical caching and reinforcement learning-based self-compression for agent trajectories; **MemOCR** (Shi et al., 2026), which improves robustness under strict memory budgets through layout-aware visual encoding and adaptive density control; and **OCR-Memory** (Li et al., 2026), which stores interaction histories as images and retrieves evidence through locate-and-transcribe pipelines. These works demonstrate that visual memory significantly improves efficiency compared with raw text serialization. 

However, existing visual memory agents face three major limitations. First, they are largely **textcentric** : images serve primarily as containers for rendered text rather than native carriers of multimodal user data such as photos and behavioral records. Second, many methods rely on **reinforcement learning** for memory optimization, resulting in high training costs and weak cross-domain generalization. Third, they focus on **appearance-level storage** and lack explicit modeling of temporal dependencies and causal relations, limiting their support for long-horizon personalized decision- 

### making. 

Our proposed _ScrapMem_ differs by treating memory as multimodal scrapbook pages. It unifies heterogeneous personal data into compact visual carriers, introduces Optical Forgetting for progressive compression, and incorporates a graph-based episodic structure for causal-temporal reasoning. 

## **3 Preliminaries** 

In this section, we formalize long-term personalized referential memory QA as the task for ondevice multimodal agent memory. 

We consider long-term personalized memory to include a user’s long-term, multimodal, and multisource personal memories. We denote the multimodal personal memory corpus as _D_ , which consists of three types of raw user data: 



where _{Ii}_ denotes image memories, _{Vi}_ denotes video memories, and _{Ti}_ denotes textual memories. 

To obtain a unified representation from the raw personal memory data _D_ , we define a memory construction function _U_ that transforms the heterogeneous corpus into a standardized memory store _M_ : 



where _M_ serves as a generic and unified memory representation for all downstream retrieval and reasoning procedures. 

Given a query _q_ , the agent retrieves a set of relevant memory items _E ⊆M_ using a retriever _R_ , and generates an answer ˆ _a_ based on the retrieved evidence: 



where _E ⊆M_ denotes the retrieved evidence set. 

An answerer _A_ then generates an answer conditioned on the query and retrieved evidence: 



To model realistic long-term memory dynamics, we further define two cognitive operations in a generic form: 

**1. Memory Linking.** We define a memory linking function that establishes relational connections between memory items: 



where _N_ is the number of memory items in _M_ , and R<sup>_N×N_</sup> denotes the adjacency matrix of relational connections. 

**2. Memory Forgetting.** We define a memory forgetting function that updates memory states over time: 



which models changes in memory accessibility over time. 

## **4 Method: ScrapMem** 

Figure 2 illustrates our bio-inspired multimodal retrieval and reasoning framework. Specifically, the process leverages three core stages: Scrapbook Page Consolidation and Optical Perception, EMGraph Construction, and Optical Forgetting, which supports personalized reasoning through episodic memory retrieval. 

### **4.1 Scrapbook Page Consolidation and Optical Perception** 

Given the multimodal memory corpus _D_ defined in Eq. (1), we first organize heterogeneous user data into temporally grounded _scrapbook pages_ , which serve as the fundamental units of episodic memory. Specifically, all multimodal records within a temporal page are aggregated into a unified page representation: 



where _C_ ( _·_ ) denotes a temporal consolidation function, _St_ represents the constructed scrapbook page at time step _t_ . 

Each scrapbook page preserves both highfidelity visual content and textual information. To enable compact storage and unified processing, we introduce an _optical perception_ pipeline that transforms the raw page into textual descriptions. Concretely, a vision encoder extracts a sequence of vision tokens **Z** _t_ , while an OCR module produces textual content _Tt_ . 

To bridge the modality gap, we further project vision tokens into textual tokens via a vision-to-text 

transformation: 



where _g_ ( _·_ ) denotes a semantic description function (e.g. image captioning or summarization) that converts vision tokens into textual descriptions. 

Based on _T_<sup>˜</sup> _t_ , a large language model extracts semantic nodes, and we directly incorporate raw vision tokens as visual nodes to form a hybrid node set: 



where _XLLM_ ( _·_ ) denotes an LLM-based semantic extraction function that identifies entities, events, and their relations, and **Z** _t_ denotes the raw vision tokens treated as explicit visual graph nodes. This process establishes an index–content separation: scrapbook pages retain raw multimodal evidence, while the hybrid node set integrates textual semantics and visual features for downstream retrieval. 

### **4.2 EM-Graph Construction** 

To enable structured reasoning over long-term memories, we organize the extracted node sets into an Episodic Memory Graph (EM-Graph). The EM-Graph is defined as an event-structured graph _G_ = ( _V, P_ ), where _V_ =<sup>�</sup> _t_<sup>_Vt_denotes the global</sup> node set and _P_ denotes the set of all episodic memory paths. 

Within each scrapbook page, related nodes are arranged into _Episodic Memory Paths (EM-Paths)_ , which capture localized causal and logical event chains. Each EM-Path is an ordered subset of nodes originating from the same temporal page: 



where _k_ indexes distinct semantic paths within page _t_ . Intuitively, EM-Paths model coherent eventcentric narratives (e.g., _diagnosis → treatment → recovery_ ), forming the basic units for multi-hop reasoning. 

To facilitate efficient matching during retrieval, we explicitly encode node–path relationships via a binary incidence matrix (Q-matrix): 



where _P_ = _{Pi}_ denotes the set of all EM-Paths. This structure enables efficient matching between 







<!-- Start of picture text -->
Temporal<br>… Consolidation …<br><!-- End of picture text -->



<!-- Start of picture text -->
…<br>Images Videos Texts<br><!-- End of picture text -->





<!-- Start of picture text -->
Vision Encoder OCR Vision Decoder<br><!-- End of picture text -->

































































<!-- Start of picture text -->
Nodes<br>Semantic<br>Node<br>Visual<br>Node<br><!-- End of picture text -->







<!-- Start of picture text -->
Updated EM-Graph<br>Prune<br>Storage & Computation Cognitive Filtering for<br>Efficiency Stable Reasoning<br><!-- End of picture text -->







<!-- Start of picture text -->
Q-matrix<br>…<br>1 1 0 … 1<br>0 1 1 … 0<br>… … … … … …<br>1 0 0 … 1<br><!-- End of picture text -->





















<!-- Start of picture text -->
Answerer<br><!-- End of picture text -->













<!-- Start of picture text -->
Diagnosis: Influenza<br>Treatment: Medication<br>and rest.<br><!-- End of picture text -->

















<!-- Start of picture text -->
…<br><!-- End of picture text -->









Figure 2: Overview of the ScrapMem. (1) **Consolidation and Perception** : Unifies heterogeneous records (images, videos, text) into hybrid representations via OCR and vision-to-text extraction. (2) **EM-Graph Construction** : Organizes nodes into an Episodic Memory Graph with event-centric paths (EM-Paths) for structured retrieval and multi-hop reasoning. (3) **Optical Forgetting** : Compresses outdated memories through temporal degradation to reduce costs while preserving salient knowledge. The system retrieves relevant EM-Paths to generate personalized, evidence-grounded responses. 

query nodes and candidate paths by measuring node overlap. 

For retrieval, given an input query _q_ , we first process _q_ through the same optical perception and LLM extraction pipeline to yield a set of query nodes. Following the problem formulation in Preliminaries, our retriever _R_ leverages the node–path incidence matrix _Q_ to measure semantic overlap between query nodes and graph nodes, and returns the top- _k_ most relevant EM-Paths as retrieved memory evidence: 



where _E ⊆M_ denotes the retrieved evidence set consisting of relevant episodic memory paths. The retrieved evidence _E_ is then fed into the answerer _A_ for downstream reasoning and response generation, producing the final predicted answer ˆ _a_ = _A_ ( _q, E_ ). 

Instead of modeling raw pixel-level degradation explicitly, we formulate the forgetting process as a time-dependent lossy transformation: 



where _Dτ_ ( _·_ ) is a temporal degradation operator that gradually eliminates trivial visual details and redundant textual contents from the original scrapbook page. 

As the degree of forgetting intensifies, finegrained visual and textual clues within the scrapbook page become less accessible, which inevitably degrades the optical perception and semantic node extraction procedure. Accordingly, the original hybrid node set evolves into a condensed subset: 



### **4.3 Optical Forgetting** 

To model long-term memory updating under limited storage and cognitive constraints, we propose an _Optical Forgetting_ mechanism to gradually compress and fade outdated scrapbook pages over time. 

For a scrapbook page at time step _t_ , its information fidelity decays with temporal interval _τ_ . 

where only semantically salient and structurally critical nodes are retained after temporal fading. 

This condensation further drives the evolution of the event-structured EM-Graph. Nodes that can no longer be reliably perceived or semantically interpreted are eliminated, and the corresponding episodic memory paths containing these faded nodes are pruned. The evolved graph after Optical 

Forgetting is formalized as: 



where _V_<sup>(</sup><sup>_τ_)</sup> denotes the pruned global node set, and _P_<sup>(</sup><sup>_τ_)</sup> is the condensed collection of survived EM-Paths. The evolved graph preserves high-level causal and event-level semantic structures while discarding transient, noisy, and time-decayed details. 

From the system perspective, Optical Forgetting plays two essential roles in our memory framework. First, it alleviates storage and computational overhead by compacting obsolete long-term memories within the memory store _M_ . Second, it acts as a native cognitive filtering mechanism, ensuring that downstream retrieval and multi-hop reasoning rely on stable memory patterns. 

## **5 Experiments and Results** 

### **5.1 Experimental Setup** 

**Datasets and Metrics.** We evaluate ScrapMem on ATM-Bench (Mei et al., 2026), a challenging longterm multimodal personalized memory benchmark containing four years of real-world personal data across heterogeneous sources (emails, images, and videos). Following the official standard protocol, we report Question Type Score (QS) for answer accuracy, Recall@10 (R@10) for retrieval quality, and Joint@10 to measure end-to-end performance. We further break down performance over three question types: Number (N), List Recall (R), and Open-ended (O). 

**Baselines.** We compare ScrapMem against two categories of baselines: (1) **Memory Agents** , including **A-Mem** (Xu et al., 2026) and **Mem0** (Chhikara et al., 2025), (2) **RAG Systems** : represented by **HippoRAG2** (Gutiérrez et al., 2025) and **ATM-RAG** (Mei et al., 2026). We also include an **Oracle** setting with ground-truth evidence as the performance upper bound. 

**Implementation Details.** We access GPT-5-mini via the OpenAI API for the LLM-based judge, we employ Qwen3-VL-2B-Instruct (Bai et al., 2025a) as the memory processor, all-MiniLM-L6v2 (Reimers and Gurevych, 2019) as the default retriever embedding model, and set the retrieval budget top- _k_ =10. 

### **5.2 Main Results** 

In this section, we conduct extensive experiments on ATM-Bench to evaluate the overall performance improvement. Table 1 reports the main results. 

**Overall Performance.** The experimental results demonstrate that ScrapMem (No-Forget) achieves a Joint@10 score of 51.0% on the full ATM-Bench dataset, outperforming the previous baseline ATMRAG (48.6%) and establishing a new state-of-theart performance on this benchmark. These results suggest that the proposed framework benefits from scrapbook-based aggregation and structured retrieval, which leverages Scrapbook pages for multimodal aggregation and EM-Graph for structured path indexing. ScrapMem surpasses baseline methods on complex cross-modal memory QA tasks. 

**Performance on List Recall Questions.** ScrapMem (No-Forget) demonstrates a consistent improvement on the challenging List Recall (R) task, achieving a score of 50.4%, which significantly outperforms HippoRAG2 (39.3%) and ATM-RAG (32.4%). When processing fragmented, heterogeneous evidence, the Scrapbook Page aggregates daily texts and images into a unified visual layout. This enables the model to capture correlated contextual information comprehensively during retrieval, improving the completeness of personalized memory retrieval in complex scenarios. 

**High Retrieval Precision.** ScrapMem (No-Forget) achieves superior retrieval performance with an R@10 score of 70.3%, making it the only system across all baselines to exceed 70%. This result verifies the efficacy of the EM-Graph mechanism and the two-stage retrieval pipeline. The hybrid strategy first performs daily-level matching and then fine-grained evidence reranking, improving overall retrieval recall. 

**Robust Memory Forgetting.** After adopting Optical Forgetting, with degraded visual inputs, ScrapMem still maintains competitive performance, achieving a Joint@10 score of 46.9% and an R@10 score of 66.1%. In particular, performance under Optical Forgetting substantially surpasses A-Mem (44.0%) and Mem0 (41.8%), and reaches the same level as HippoRAG2 (46.9%). This indicates that the nodes and EM-Paths extracted and stored in the EM-Graph maintain stable semantic structures when visual information is impaired. Furthermore, Optical Forgetting serves as an effective mecha- 

|**#**|**System**|**Memory**|||**ATM-Ben**|**ch**|||
|---|---|---|---|---|---|---|---|---|
|||**Rep.**|**QS**|**R@10**|**Joint@10**|**N**|**R**|**O**|
|_Upp_|_er / Lower Bounds_||||||||
|1|No-Evidence|–|0.2|–|–|0.0|0.0|0.6|
|2|Oracle|DM|70.0|–|–|81.8|69.3|61.9|
|3|Oracle|SGM|77.8|–|–|85.0|90.4|69.5|
|_Mem_|_ory Agents_||||||||
|4|A-Mem (Piled)|DM|46.1|66.6|44.0|55.0|27.0|44.9|
|5|A-Mem (Linked)|DM|44.8|66.4|42.8|57.2|16.9|43.6|
|6|Mem0_Agentic_|DM|43.5|61.9|41.8|57.2|25.9|48.4|
|7|Mem0_Plain_|DM|41.5|61.9|38.4|58.6|25.9|33.7|
|_RAG_|_Systems_||||||||
|8|HippoRAG2|DM|42.9|66.4|41.5|58.6|34.9|34.1|
|9|HippoRAG2|SGM|47.7|69.6|46.9|59.4|39.3|41.8|
|10|Self-RAG|DM|42.1|61.8|42.8|46.4|33.1|30.9|
|11|Self-RAG|SGM|50.3|68.7|48.2|59.7|35.3|48.4|
|12|ATM-RAG|DM|42.0|61.8|41.3|50.6|31.0|38.9|
|13|ATM-RAG|SGM|51.0|68.7|48.6|**60.3**|32.4|48.2|
|_Ours_|||||||||
|14|**ScrapMem (No-Forget)**|Graph|**52.5**|**70.3**|**51.0**|57.2|**50.4**|**48.8**|
|15|**ScrapMem**|Graph|48.4|66.1|46.9|55.3|45.3|42.8|



Table 1: Overall performance comparison across models on the ATM-Bench dataset. QS is the overall comprehensive metric. N, R, and O denote the accuracy of Number, List Recall, and Open-ended questions. ScrapMem (No-Forget) achieves state-of-the-art results on Joint@10 and the R@10, and surpasses existing baseline methods across key metrics. 

nism to filter redundant information. 

### **5.3 Sensitivity Analysis of Optical Forgetting** 

|**Confguration**|**JPEG (Q)**|**Scale (S)**|**Boundaries (T)**|
|---|---|---|---|
|No-Forget|100 / 100 / 100|1.0 / 1.0 / 1.0|N/A|
|Very_Soft|95 / 82 / 70|1.0 / 0.95 / 0.85|180 / 730d|
|Softer_Old|90 / 75 / 60|1.0 / 0.90 / 0.80|180 / 730d|
|Timed-Gentle|90 / 70 / 40|1.0 / 0.85 / 0.60|180 / 730d|
|Boundary_365|95 / 75 / 55|1.0 / 0.90 / 0.75|365 / 900d|



Table 2: Hyperparameter settings for different forgetting strategies, ordered by increasing degree of information compression. _Q_ and _S_ and _T_ represent the quality factors, scaling factors, and temporal stage boundaries (in days) for Recent/Mid-term/Old stages, respectively. 

To evaluate the stability of ScrapMem under varying degrees of visual memory degradation, we design five forgetting configurations in Table 2, ordered by increasing levels of information compression. Each setting specifies a distinct fidelitystorage trade-off through three parameters: JPEG quality ( _Q_ ), resolution scaling factor ( _S_ ), and temporal stage boundaries ( _T_ ) for Recent, Mid-term, and Old memories, respectively. 

Figure 3 presents the Recall@ _K_ curves under different experimental configurations. The _NoForget_ setting acts as the performance upper bound. 



<!-- Start of picture text -->
90<br>80<br>70<br>60<br>50<br>No-Forget<br>Very_Soft<br>40 Softer Timed-Gentle_ Old<br>Boundary_365<br>30<br>1 5 10 25 50 100<br>K (Top-K retrieved items)<br>Recall (%)<br><!-- End of picture text -->

Figure 3: Retrieval performance (Recall@ _K_ ) under varying Optical Forgetting intensities. The clustering of different forgetting curves demonstrates that ScrapMem is highly robust to specific hyperparameter configurations. 

Notably, the curves of all forgetting-enabled variants achieve similar results with nearly identical trends. Specifically, even with severe visual degradation ranging from the mild _Very_Soft_ setting to the aggressive _Boundary_365_ constraint, the R@10 results remain stable around 66%, demonstrating that model performance is robust to varying visual corruption intensities. 

This finding confirms the core insight of ScrapMem: retrieval performance does not rely heavily on high-quality visual inputs. Instead, structural nodes and temporal-spatial logic paths modeled in the _EM-Graph_ construct a stable semantic structure for memory retrieval. Benefiting from this design, our method preserves stable recall performance even under severe visual compression and quality reduction for storage optimization. Such advantages enhance the practical robustness of our framework, making it well-suited for real-world heterogeneous on-device deployment. 

### **5.4 Storage Efficiency** 

**Storage Efficiency.** Figure 4 quantifies the storage–performance trade-off of ScrapMem. Compared to the raw-data baseline (4302.9 MiB), ScrapMem (No-Forget) already reduces storage by 78.5% while achieving the best performance (51.0% Joint@10). With Optical Forgetting enabled, storage can be further reduced to 299.5 MiB (93.0% saving) under the _Timed-Gentle_ configuration, while retaining over 90% of peak performance (46.3%). Other configurations exhibit similar behavior, consistently achieving 88–92% storage reduction with marginal performance variation. These results show that ScrapMem effectively decouples storage footprint from end-to-end QA performance, enabling aggressive compression with controlled degradation. This validates our design goal of supporting storage-constrained, on-device deployment. More storage efficiency details are provided in Table 3. 

## **6 Conclusion** 

ScrapMem proposes a bio-inspired, on-device multimodal personalized memory framework built with scrapbook pages and Optical Forgetting. By unifying heterogeneous user data into compact scrapbook pages and modeling memory decay via progressive resolution degradation, we substantially improve storage efficiency while preserving core semantics. The episodic memory graph further structures events into EM-Paths to strengthen longrange reasoning. Extensive experiments on ATMBench show that ScrapMem achieves state-of-theart performance, supports up to 93% storage reduction, and maintains robust reasoning under visual degradation, demonstrating its effectiveness for privacy-preserving, resource-efficient long-term 



<!-- Start of picture text -->
53<br>Original (Raw)<br>No-Forget<br>52 Very_Soft<br>Softer_Old<br>51 Timed-Gentle<br>Boundary_365<br>50<br>49<br>48<br>47<br>46<br>45<br>44 103 104<br>Total Storage Footprint (MiB)<br>Joint@10 %<br><!-- End of picture text -->

Figure 4: **Storage–performance trade-off on ATMBench (Joint@10).** The x-axis uses a logarithmic scale. ScrapMem (Timed-Gentle, orange star) reduces storage by 93.0% relative to the raw-data baseline while retaining over 90% of SOTA performance (46.3% vs. 51.0%). The Pareto frontier indicates strong efficiency and graceful performance degradation, supporting ondevice deployment. 

personalized agent memory on edge devices. 

## **Limitations** 

ScrapMem relies on visual rendering and optical perception modules, whose performance may degrade under extremely aggressive optical forgetting or highly cluttered multimodal layouts. Additionally, the EM-Graph construction depends on LLMbased semantic extraction, which can introduce noise in event relation modeling. Since the framework is tailored for on-device multimodal memory, it may require additional adaptation to generalize to open-world interactive agents with continuous tool use and dynamic environment feedback. 

## **Ethics and Broader Impact** 

All experiments adopt public standard benchmarks, and no private sensitive data is involved throughout the research. The proposed memory framework aims to promote efficient and stable deployment of on-device multimodal agents, and will not produce biased or harmful results. 

## **References** 

Sina Abdollahi, Mohammad M Maheri, Javad Forough, Amir Al Sadi, Josh Millar, David Kotz, Marios Kogias, and Hamed Haddadi. 2026. Agentee: Confidential llm agent execution on edge devices. In _Proceed-_ 

_ings of the Sixth European Workshop on Machine Learning and Systems_ , pages 473–480. 

- Shuai Bai, Yuqi Cai, Ruoyi Chen, Kai Chen, Xu Chen, Zhihao Cheng, and 1 others. 2025a. Qwen3-vl technical report. _arXiv preprint arXiv:2511.21631_ . 

- Shuai Bai, Keqin Chen, Xuejing Liu, Jialin Wang, Wenbin Ge, and 1 others. 2025b. Qwen2.5-vl technical report. _arXiv preprint arXiv:2502.13923_ . 

- TING BAI, JIAYANG FAN, XIAOSHUAI WEN, JIAZHENG KANG, HENGZHI LAN, RUOCHEN ZHAO, PINGZHENG WU, ZEPENG ZHANG, YUTIAN ZHONG, GEZI LI, and 1 others. 2025. Survey on ai memory: Theories, taxonomies, evaluations, and emerging trends. 

- Ting Bai, Le Huang, Yue Yu, Cheng Yang, Cheng Hou, Zhe Zhao, and Chuan Shi. 2025. Efficient multi-task prompt tuning for recommendation. _ACM Transactions on Information Systems_ , 43(4). 

- Sebastian Borgeaud, Arthur Mensch, Jordan Hoffmann, Trevor Cai, Eliza Rutherford, Katie Millican, George Bm Van Den Driessche, Jean-Baptiste Lespiau, Bogdan Damoc, Aidan Clark, and 1 others. 2022. Improving language models by retrieving from trillions of tokens. In _International conference on machine learning_ , pages 2206–2240. PMLR. 

- Tom Brown, Benjamin Mann, Nick Ryder, Melanie Subbiah, Jared Kaplan, and 1 others. 2020. Language models are few-shot learners. In _Advances in Neural Information Processing Systems (NeurIPS)_ , volume 33, pages 1877–1901. 

- Dongqi Cai, Shangguang Wang, Chen Peng, Zeling Zhang, and Mengwei Xu. 2024. Recall: Empowering multimodal embedding for edge devices. _arXiv preprint arXiv:2409.15342_ . 

- Jialin Chen, Ziyu Zhao, Gaukhar Nurbek, Aosong Feng, Ali Maatouk, Leandros Tassiulas, Yifeng Gao, and Rex Ying. 2026. Trace: Grounding time series in context for multimodal embedding and retrieval. _Advances in Neural Information Processing Systems_ , 38:2440–2472. 

- Zhe Chen, Weiyun Wang, Yue Cao, Yangzhou Liu, Zhangwei Gao, Erfei Cui, Jinguo Zhu, Shenglong Ye, Hao Tian, Zhaoyang Liu, and 1 others. 2024. Expanding performance boundaries of open-source multimodal models with model, data, and test-time scaling. _arXiv preprint arXiv:2412.05271_ . 

- Prateek Chhikara, Dev Khant, Saket Aryan, Taranjeet Singh, and Deshraj Yadav. 2025. Mem0: Building production-ready ai agents with scalable long-term memory. _arXiv preprint arXiv:2504.19413_ . 

- Darren Edge, Ha Trinh, Newman Cheng, Joshua Bradley, Alex Chao, Apurva Mody, Steven Truitt, Dasha Metropolitansky, Robert Osazuwa Ness, and Jonathan Larson. 2024. From local to global: A graph rag approach to query-focused summarization. _arXiv preprint arXiv:2404.16130_ . 

- Lang Feng, Fuchao Yang, Feng Chen, Xin Cheng, Haiyang Xu, Zhenglin Wan, Ming Yan, and Bo An. 2026. Agentocr: Reimagining agent history via optical self-compression. _arXiv preprint arXiv:2601.04786_ . 

- Yicheng Fu, Raviteja Anantha, and Jianpeng Cheng. 2025. Camphor: Collaborative agents for multi-input planning and high-order reasoning on device. In _Proceedings of the 1st Workshop for Research on Agent Language Models (REALM 2025)_ , pages 33– 51, Vienna, Austria. Association for Computational Linguistics. 

- Bernal J Gutiérrez, Yiheng Shu, Yu Gu, Michihiro Yasunaga, and Yu Su. 2024. Hipporag: Neurobiologically inspired long-term memory for large language models. _Advances in neural information processing systems_ , 37:59532–59569. 

- Bernal Jiménez Gutiérrez, Yiheng Shu, Weijian Qi, Sizhe Zhou, and Yu Su. 2025. From rag to memory: Non-parametric continual learning for large language models. _arXiv preprint arXiv:2502.14802_ . 

- Kuang-Huei Lee, Xinyun Chen, Hiroki Furuta, John F. Canny, and Ian Fischer. 2024. A human-inspired reading agent with gist memory of very long contexts. In _Proceedings of the 41st International Conference on Machine Learning_ , volume 235 of _Proceedings of Machine Learning Research_ , pages 22928–22951. PMLR. 

- Patrick Lewis, Ethan Perez, Aleksandra Piktus, Fabio Petroni, Vladimir Karpukhin, Naman Goyal, Heinrich Küttler, Mike Lewis, Wen-tau Yih, Tim Rocktäschel, and 1 others. 2020. Retrieval-augmented generation for knowledge-intensive nlp tasks. _Advances in neural information processing systems_ , 33:9459– 9474. 

- Jinze Li, Yang Zhang, Xin Yang, Jiayi Qu, Jinfeng Xu, Shuo Yang, Junhua Ding, and Edith Cheuk-Han Ngai. 2026. Ocr-memory: Optical context retrieval for long-horizon agent memory. _arXiv preprint arXiv:2604.26622_ . 

- Junming Liu, Yifei Sun, Weihua Cheng, Haodong Lei, Yirong Chen, Licheng Wen, Xuemeng Yang, Daocheng Fu, Pinlong Cai, Nianchen Deng, Yi Yu, Shuyue Hu, Botian Shi, and Ding Wang. 2025. Memverse: Multimodal memory for lifelong learning agents. _ArXiv_ , abs/2512.03627. 

- Miao Lu, Weiwei Sun, Weihua Du, Zhan Ling, Xuesong Yao, Kang Liu, and Jiecao Chen. 2025. Scaling llm multi-turn rl with end-to-end summarizationbased context management. _arXiv preprint arXiv:2510.06727_ . 

- Yun Luo, Zhen Yang, Fandong Meng, Yafu Li, Jie Zhou, and Yue Zhang. 2025. An empirical study of catastrophic forgetting in large language models during continual fine-tuning. _IEEE Transactions on Audio, Speech and Language Processing_ . 

- Adyasha Maharana, Dong-Ho Lee, Sergey Tulyakov, Mohit Bansal, Francesco Barbieri, and Yuwei Fang. 2024. Evaluating very long-term conversational memory of llm agents. In _Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)_ , pages 13851– 13870. 

- James L McClelland, Bruce L McNaughton, and Randall C O’Reilly. 1995. Why there are complementary learning systems in the hippocampus and neocortex: insights from the successes and failures of connectionist models of learning and memory. _Psychological review_ , 102(3):419. 

- Jingbiao Mei, Jinghong Chen, Guangyu Yang, Xinyu Hou, Margaret Li, and Bill Byrne. 2026. According to me: Long-term personalized referential memory qa. _arXiv preprint arXiv:2603.01990_ . 

- Charles Packer, Vivian Fang, Shishir_G Patil, Kevin Lin, Sarah Wooders, and Joseph_E Gonzalez. 2023. Memgpt: towards llms as operating systems. 

- Joon Sung Park, Joseph O’Brien, Carrie Jun Cai, Meredith Ringel Morris, Percy Liang, and Michael S. Bernstein. 2023. Generative agents: Interactive simulacra of human behavior. In _Proceedings of the 36th Annual ACM Symposium on User Interface Software and Technology (UIST)_ , pages 1–22. 

- Nils Reimers and Iryna Gurevych. 2019. Sentence-bert: Sentence embeddings using siamese bert-networks. In _Proceedings of the 2019 conference on empirical methods in natural language processing and the 9th international joint conference on natural language processing (EMNLP-IJCNLP)_ , pages 3982–3992. 

- Yaorui Shi, Shugui Liu, Yu Yang, Wenyu Mao, Yuxin Chen, Qi Gu, Hui Su, Xunliang Cai, Xiang Wang, and An Zhang. 2026. Memocr: Layout-aware visual memory for efficient long-horizon reasoning. _arXiv preprint arXiv:2601.21468_ . 

- Weinan Sun, Madhu Advani, Nelson Spruston, Andrew Saxe, and James E Fitzgerald. 2023. Organizing memories for generalization in complementary learning systems. _Nature neuroscience_ , 26(8):1438–1448. 

- Cheng Tan, Jingxuan Wei, Linzhuang Sun, Zhangyang Gao, Siyuan Li, Bihui Yu, Ruifeng Guo, and Stan Z Li. 2024. Retrieval meets reasoning: Even highschool textbook knowledge benefits multimodal reasoning. _arXiv preprint arXiv:2405.20834_ . 

- Mamatha Thota, Dewei Yi, and Georgios Leontidis. 2023. Lleda—lifelong self-supervised domain adaptation. _Knowledge-Based Systems_ , 279:110959. 

   - Haoran Wei, Yaofeng Sun, and Yukun Li. 2025. Deepseek-ocr: Contexts optical compression. _arXiv preprint arXiv:2510.18234_ . 

   - Biao Wu, Yanda Li, Zhiwei Zhang, Yunchao Wei, Meng Fang, and Ling Chen. 2024. Foundations and recent trends in multimodal mobile agents: A survey. _arXiv preprint arXiv:2411.02006_ . 

   - Jiajun Xu, Zhiyuan Li, Wei Chen, Qun Wang, Xin Gao, Qi Cai, and Ziyuan Ling. 2024. On-device language models: A comprehensive review. _arXiv preprint arXiv:2409.00088_ . 

   - Wujiang Xu, Zujie Liang, Kai Mei, Hang Gao, Juntao Tan, and Yongfeng Zhang. 2026. A-mem: Agentic memory for llm agents. _Advances in Neural Information Processing Systems_ , 38:17577–17604. 

   - Shengyuan Ye, Bei Ouyang, Tianyi Qian, Liekang Zeng, Mu Yuan, Xiaowen Chu, Weijie Hong, and Xu Chen. 2025. Venus: An efficient edge memoryand-retrieval system for vlm-based online video understanding. _arXiv preprint arXiv:2512.07344_ . 

   - Zhongkai Yu, Shengwen Liang, Tianyun Ma, Yunke Cai, Ziyuan Nan, Di Huang, Xinkai Song, Yifan Hao, Jie Zhang, Tian Zhi, Yongwei Zhao, Zidong Du, Xing Hu, Qi Guo, and Tianshi Chen. 2024. Cambricon-llm: A chiplet-based hybrid architecture for on-device inference of 70b llm. In _2024 57th IEEE/ACM International Symposium on Microarchitecture (MICRO)_ , pages 1474–1488. 

   - Delong Zeng, Yuexiang Xie, Yaliang Li, and Ying Shen. 2025. Enhancing multimodal retrieval via complementary information extraction and alignment. In _Proceedings of the 63rd Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)_ , pages 22092–22105. 

   - Zeyu Zhang, Rui Li, Xiaoyan Zhao, Yang Zhang, Wenjie Wang, Xu Chen, and Tat-Seng Chua. 2026. Nextmem: Towards latent factual memory for llmbased agents. _arXiv preprint arXiv:2603.15634_ . 

   - Yaowei Zheng, Richong Zhang, Junhao Zhang, Yanhan Ye, and Zheyan Luo. 2024. Llamafactory: Unified efficient fine-tuning of 100+ language models. In _Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics (Volume 3: System Demonstrations)_ , pages 400–410. 

   - Wanjun Zhong, Lianghong Guo, Qiqi Gao, He Ye, and Yanlin Wang. 2024. Memorybank: Enhancing large language models with long-term memory. In _Proceedings of the AAAI conference on artificial intelligence_ , volume 38, pages 19724–19731. 

- Bin Wang, Fan Wang, Pingping Wang, Jinyu Cong, Yang Yu, Yilong Yin, Zhongyi Han, and Benzheng Wei. 2026. Agentic unlearning: When llm agent meets machine unlearning. _arXiv preprint arXiv:2602.17692_ . 

## **A More Experiment Details** 

This appendix provides additional implementation details of ScrapMem, including the prompt templates used for semantic extraction, the formal algorithms for EM-Graph construction and pruning, and the evaluation metrics adopted from ATMBench. 

### **A.1 Formal Algorithms** 

|**Confguration**|**Scrapbook**|**Total Storage**|**Saving**|**Joint@10**|
|---|---|---|---|---|
|Original Base|—|4302.9 MiB|—|—|
|ScrapMem (No-Forget)|896.0 MiB|923.7 MiB|-78.5%|**51.0%**|
|ScrapMem (Timed-Gentle)|272.0 MiB|**299.5 MiB**|**-93.0%**|46.3%|
|ScrapMem (Softer_Old)|338.0 MiB|363.0 MiB|-91.6%|46.1%|
|ScrapMem (Very_Soft)|421.0 MiB|446.0 MiB|-89.6%|46.9%|
|ScrapMem (Boundary_365)|481.0 MiB|506.0 MiB|-88.2%|46.9%|



Table 3: Storage efficiency analysis. Total storage includes both Scrapbook pages and EM-graph. 

### **1 Node Extraction Prompt** 

#### **System Prompt** 

You extract semantic memory nodes from a single email for memory retrieval. Return ONLY a JSON object with key "semantic_nodes" (array of 3-8 concise phrases). Focus on named entities (people, places, brands, products), key objects, actions, events, and concrete time mentions. Use short lowercase phrases. Do NOT echo the email field names. Do NOT include the words Subject/Summary/Detail. 

#### **User Template (few-shot)** 

Here are examples of the desired behaviour. 

Input: Day: 2022-05-07 Timestamp: 2022-05-07T09:12 Subject: Hotel booking confirmation Short summary: Booked Grand Plaza Lisbon for 2 nights Detail: Your reservation at Grand Plaza Lisbon from May 10 to May 12 is confirmed. Total 240 EUR. 

Output: 

{"semantic_nodes": ["grand plaza lisbon", "hotel booking", "2 nights", "may 10", "may 12", "240 eur", "reservation"]} 

_Default Settings:_ max_tokens=256, temperature=0.0. 

Figure 5: Prompt for entity node extraction. 

### **2 Query Node Extraction** 

#### **System Prompt** 

You extract semantic memory nodes from a user’s question so we can match them against a memory graph. Return JSON ONLY with key "semantic_nodes" (array of 3-10 concise phrases). Focus on entities (people, places, brands, products), objects, actions, events, and concrete time mentions. Use lowercase, short phrases, no stop words. 

#### **User Template (few-shot)** 

Q: On 2022-05-10 in Lisbon, what hotel did I book and how many nights? A: {"semantic_nodes": ["2022-05-10", "lisbon", "hotel booking", "number of nights", "reservation"]} Q: {question} Output JSON only (no markdown, no explanation). _Default Settings:_ max_tokens=200, temperature=0.0, timeout=30s. 

Figure 6: Prompt for query-side semantic node extraction. 

### **3 ScrapMem: Page Perception & EM-Path consolidation** 

#### **1. Page Perception (Multimodal System)** 

You analyze a rendered daily scrapbook page. Read all visible text carefully, including email snippets, timestamps, IDs, signs, menus, posters, and other OCR. Also summarize the non-text visual evidence. Respond with a single JSON object with keys "ocr_text", "visual_summary", and "salient_items". 

#### **2. Path Summary Prompt** 

Convert a daily scrapbook perception into a compact episodic memory path. Return only a JSON object with keys "semantic_nodes" (list of at most 10 short phrases) and "em_path" (one concise sentence summarizing the day). 

Date: {date} 

Use OCR and visual evidence to build semantic nodes and a path. {perception_text} 

Figure 7: Two-stage prompts for scrapbook page perception and path consolidation. 

### **Algorithm 1:** Semantic Node Merging and Canonical Update 

**Require:** Extracted hybrid node set from current page _Vt_ ; Global node set _V_ ; Canonical threshold _τ_ ; Encoder model _ϕ_ ( _·_ ) **Ensure:** Updated global node set _V_ and consolidated representations 

**1 foreach** _vi ∈Vt_ **do 2 h** _i ← ϕ_ ( _vi_ ) ; // Compute latent embedding for the extracted node **3** _v_<sup>_∗_</sup> _←_ None; **4** Sim _max ←_ 0; **5 foreach** _vj ∈V_ **do 6 h** _j ← ϕ_ ( _vj_ ) ; // Retrieve embedding of existing global node **7** Sim( **h** _i,_ **h** _j_ ) _← ∥_ **hh** _i_<sup>_⊤_</sup> _<u>i∥∥</u>_<sup>**h**</sup> **h**<sup>_<u>j</u>_</sup> _j ∥_<sup>;</sup> // Measure Cosine Similarity **8 if** _Sim_ ( **h** _i,_ **h** _j_ ) _> Simmax_ **then 9** Sim _max ←_ Sim( **h** _i,_ **h** _j_ ); **10** _v_<sup>_∗_</sup> _← vj_ ; **11 if** _Simmax ≥ τ_ **then 12** Merge _vi_ into _v_<sup>_∗_</sup> ; // Consolidate _vi_ to an existing canonical node in EM-Graph **13** Update center/metadata of _v_<sup>_∗_</sup> using _vi_ ; **14 else 15** _V ←V ∪{vi}_ ; // Insert _vi_ as a new semantic node in _G_ 

**16 return** _V_ 

### **Algorithm 2:** EM-Graph Pruning via Optical Forgetting 

**Require:** Current EM-Graph _G_ = ( _V, P_ ); Incidence matrix _Q ∈{_ 0 _,_ 1 _}_<sup>_|P|×|V|_</sup> ; Original node set _Vt_ ; Faded node set _Vt_<sup>(</sup><sup>_τ_)</sup> generated by _Dτ_ ( _·_ ) **Ensure:** Evolved graph _G_<sup>(</sup><sup>_τ_)</sup> = ( _V_<sup>(</sup><sup>_τ_)</sup> _, P_<sup>(</sup><sup>_τ_)</sup> ) and updated Q-matrix 

// Identify nodes lost due to temporal degradation (Optical Forgetting) **1** _Vlost ←{vj ∈Vt | vj ∈V/ t_<sup>(</sup><sup>_τ_)</sup> _}_ ; **2 foreach** _vj ∈Vlost_ **do** 

// Locate all episodic memory paths _Pi_ associated with the faded node _vj_ **3 foreach** _Pi ∈{P ∈P | Qij_ = 1 _}_ **do 4** _Qij ←_ 0 ; // Update the binary relationship in Q-matrix **5 if** _Pi fails to maintain semantic/causal coherence_ **then 6** _P ←P \ {Pi}_ ; // Prune the fragmented episodic memory path 

// Check if node _vj_ is no longer linked to any valid EM-Path **7 if**<sup>�</sup><sup>_|P|_</sup> _i_ =1<sup>_Qij_== 0</sup><sup>**then**</sup> **8** _V ←V \ {vj}_ ; // Eliminate obsolete node from the global set **9** _G ←_ Purge( _G, vj_ ) ; // Remove node and orphan edges from the EM-Graph 

**10 return** _G_<sup>(</sup><sup>_τ_)</sup> = ( _V, P_ ) _, Q_ 

### **A.2 Evaluation Metrics** 

Following ATM-Bench (Mei et al., 2026), we evaluate both answer correctness and retrieval quality. 

**Question Type Score (QS).** ATM-Bench defines three answer categories: Number, List Recall, and Open-ended. The overall Question Type Score is computed as: 



where _a_ and ˆ _a_ denote the ground-truth and predicted answers. 

**Exact Match (EM).** For numerical questions, Exact Match is used: 



**Jaccard Similarity.** For list-recall questions, ATM-Bench evaluates overlap using Jaccard similarity: 



**Retrieval Recall.** Given the ground-truth evidence set _E_ and retrieved evidence _E_<sup>ˆ</sup> _k_ , Recall@k is defined as: 



**Joint Metric.** ATM-Bench further combines answer correctness and retrieval quality through Joint@k: 

Table 4: Failure breakdown across all 568 incorrect Timed-Gentle predictions. 

|Failure type|Count|Share|
|---|---|---|
|EM-Graph|333|58.6%|
|Optical Forgetting|68|12.0%|
|LLM Reasoning|167|29.4%|



Table 5: Per-question-type failure counts. 

|Type|EM-Graph|Forgetting|LLM|
|---|---|---|---|
|Number|101|15|49|
|List Recall|70|9|24|
|Open-ended|162|44|94|



## **B Failure Case Analysis** 

To understand where ScrapMem falls short, we manually inspect incorrect predictions under the Timed-Gentle forgetting policy. Out of 1013 questions, 568 receive strictly incorrect answers. For each, we compare the forgetting run against the No-Forget baseline along two axes—retrieval recall ( _R_ @10) and answer correctness—to determine whether the root cause lies in the graph, the compression, or the QA model itself. 

**Taxonomy.** We distinguish three failure types. When forgetting _R_ @10 _<_ 1, the ground-truth evidence is absent from the retrieved context, pointing to an **EM-Graph** retrieval error. When _R_ @10 = 1 but the baseline answers correctly while the forgetting run does not, the retrieved page has been degraded beyond usability by compression—an **Optical Forgetting** error. When _R_ @10 = 1 and the baseline also fails, the evidence is present and intact but the LLM mishandles it, which we classify as an **LLM Reasoning** error. 

Tables 4–5 summarize the distribution. Retrieval errors dominate at 58.6%, with LLM reasoning at 29.4% and Optical Forgetting at 12.0%. We select 10 representative cases below—covering all three failure types, different question formats, and a range of evidence ages—to illustrate what goes wrong and why. 

### **B.1 EM-Graph Retrieval Failures** 



This metric evaluates whether the system can both retrieve the correct memory evidence and generate the correct answer. 

The most common failure pattern is straightforward: the correct evidence never appears in the top-10 retrieved results, and the model is left to guess from irrelevant memory items. This typically happens when the query is vague, the evidence is 

old, or multiple semantically similar days compete for retrieval slots. 

### **B.2 Optical Forgetting Failures** 

A defining property of Optical Forgetting is that it trades detail for storage. The cases below show where this trade-off breaks down: the correct day is retrieved, but the compressed page has lost the specific information needed to answer. Notably, all such failures involve old or mid-age evidence where compression is most aggressive. 

biguation and multi-hop inference. Addressing them would require improvements at the reasoning layer, such as chain-of-thought prompting or toolaugmented QA, rather than changes to the memory system itself. 

### **B.3 LLM Reasoning Failures** 

The remaining failures are not caused by the memory system at all. In these cases, the correct evidence is fully retrieved and uncompressed, yet the LLM still produces wrong answers—either by confusing similar entities across documents, failing at multi-hop inference, or hallucinating details not present in the evidence. 

### **B.4 Discussion** 

The cases above reveal that ScrapMem’s errors stem from three distinct bottlenecks, each calling for a different remedy. 

Graph retrieval errors (58.6%) are the primary source of failure. They tend to involve either vague queries that the graph cannot anchor to a specific day, or semantically similar dates that compete for retrieval slots. Strengthening the node extraction pipeline—for instance, by incorporating temporal expressions more aggressively during EM-Path construction—would directly address this limitation. 

Optical Forgetting errors (12.0%) are the smallest category but the most tightly coupled to our design. All such failures occur on old or mid-age evidence where compression is harshest. The pattern is consistent: coarse semantics (city, event type) survive compression, but fine-grained tokens (exact dates, times, street addresses, brand names) do not. This suggests that saliency-aware compression— preserving high-information regions while aggressively compressing the rest—could narrow the gap without sacrificing storage savings. 

LLM reasoning errors (29.4%) are orthogonal to the memory framework. These failures persist under No-Forget and reflect inherent limitations of the QA model in cross-document entity disam- 

**Case 1** _(open_end)_ — Underspecified query, old evidence 

**Q:** What bike did I own? **GT:** Triban RC 120 road bike **Pred:** King Cycles **R@10:** forget = 0.00, baseline = 0.00 **Evidence age:** old ( _≈_ 1010d) **Query nodes:** bike, owned **Diagnosis:** The query “bike” is too broad for the graph to resolve to a specific purchase record from 2022. Without more distinctive query nodes, the retriever surfaces unrelated items. 

Figure 8: EM-Graph failure: vague query with very old evidence. 

**Case 2** _(list_recall)_ — Temporal confusion across adjacent days 

**Q:** In a conference I was lucky enough to ran into Andrew Ng in person and took some photo. Can you find those photos? **GT:** 20231213_111231, 20231213_111233 **Pred:** 20231212_122223 **R@10:** forget = 0.00, baseline = 0.00 **Evidence age:** mid ( _≈_ 587d) **Query nodes:** conference, andrew ng, photo **Diagnosis:** The graph retrieves photos from the day before the conference rather than the correct day, suggesting that day-level EM-Path ranking lacks the granularity to distinguish adjacent dates within the same event. 

Figure 9: EM-Graph failure: correct event, wrong day. 

**Case 3** _(number)_ — Wrong event retrieved for numerical query 

**Q:** I remember paying for my hotel during ECCV 2024. What was the total cost? **GT:** 892.85 EUR **Pred:** 500.00 Euros **R@10:** forget = 0.00, baseline = 0.00 **Evidence age:** mid ( _≈_ 290d) **Query nodes:** 2024, eccv, hotel, total cost **Diagnosis:** The retriever finds a hotel record, but from a different trip. The EM-Path ranking does not adequately weight event-specific constraints like “ECCV,” causing cross-event interference. 

Figure 10: EM-Graph failure: numerical answer from wrong event. 

**Case 4** _(number)_ — Date erased by old-bucket compression 

**Q:** When did I get a 3M protective coverall? **GT:** 17 June 2022 **Pred:** August 31, 2022 **R@10:** forget = 1.00, baseline = 1.00 **Baseline QA:** ✓ **Evidence age:** old ( _≈_ 1131d, _q_ =40/ _s_ =0 _._ 60) **Diagnosis:** The correct page is retrieved, but at JPEG quality 40 and 60% resolution the date text is no longer legible. The model infers a plausible but wrong date from the remaining context. 

Figure 11: Optical Forgetting: date lost under aggressive old-bucket compression. 

**Case 5** _(open_end)_ — Time-of-day detail lost in mid-age evidence 

**Q:** Today is January 14, 2025. When is my visa appointment tomorrow? **GT:** 8:00 AM **Pred:** Your visa appointment is on January 15, 2025. **R@10:** forget = 1.00, baseline = 1.00 **Baseline QA:** ✓ **Evidence age:** mid ( _≈_ 195d, _q_ =70/ _s_ =0 _._ 85) **Diagnosis:** The model retrieves the correct email and correctly infers the appointment date, but the specific hour (8:00 AM) has been rendered unreadable by compression. 

Figure 12: Optical Forgetting: time-of-day lost, date preserved. 

**Case 6** _(list_recall)_ — One of two target photos drops out 

**Q:** Help me recall the photo of a cute white dog in an airport. **GT:** 20240806_161923, 20240806_161925 **Pred:** 20240806_161925 **R@10:** forget = 0.50, baseline = 1.00 **Baseline QA:** ✓ **Evidence age:** mid ( _≈_ 350d, _q_ =70/ _s_ =0 _._ 85) **Diagnosis:** Compression causes one of the two correct photos to fall out of the top-10 ranking. The model returns only the surviving item, illustrating how even partial retrieval loss directly degrades list-recall completeness. 

Figure 13: Optical Forgetting: partial evidence loss on list-recall. 

|**Case 7**_(open_end)_— Address corrupted in old evidence|
|---|
|**Q:**I had a wonderful Indian meal in Edinburgh. Where was that restaurant?|
|**GT:**13, London Road, Meadowbank, Edinburgh<br>**Pred:** 2-3, North Bank Street, The Mound, Old Town, Edinburgh...|
|**R@10:** forget = 1.00, baseline = 1.00<br>**Baseline QA:**✓|
|**Evidence age:** old (_≈_1129d,_q_=40/_s_=0_._60)|
|**Diagnosis:** The page retains enough signal to identify Edinburgh as the city, but the street-level address is no longer readable.|
|The model hallucinates a different Edinburgh address rather than abstaining.|



Figure 14: Optical Forgetting: coarse location preserved, fine-grained address lost. 

**Case 8** _(open_end)_ — Brand name hallucination 

**Q:** What was the bottle of hot sauce on the table when I had oysters yesterday? Today is May 20, 2024. **GT:** Tabasco **Pred:** Red dipping sauce **R@10:** forget = 1.00, baseline = 1.00 **Baseline QA:** _×_ **Evidence age:** mid ( _≈_ 428d) **Diagnosis:** The correct photo is retrieved and intact, but the LLM cannot read the brand label from the image and generates a generic description instead. 

Figure 15: LLM failure: cannot extract fine-grained visual detail despite full retrieval. 

**Case 9** _(open_end)_ — Entity confusion across recent emails **Q:** I am returning my Cooler Master Power Supply, what is my order number? **GT:** 4982547 **Pred:** RMA 353458 **R@10:** forget = 1.00, baseline = 1.00 **Baseline QA:** _×_ **Evidence age:** recent ( _≈_ 19d) **Diagnosis:** Both the order confirmation and the RMA email are retrieved. The LLM picks the RMA number instead of the order number—a confusion between two similar numeric identifiers that occurs even on fresh, uncompressed data. 

Figure 16: LLM failure: confuses similar entity types across documents. 

**Case 10** _(open_end)_ — Spatial reasoning error 

**Q:** Where did I have my last meal in Changsha before leaving? **GT:** A restaurant in Wangfujing Dept Store **Pred:** Suvarnabhumi Airport Main Passenger Terminal **R@10:** forget = 1.00, baseline = 0.00 **Baseline QA:** _×_ **Evidence age:** old ( _≈_ 841d) **Diagnosis:** The forgetting run retrieves the correct evidence, but the LLM confuses the departure city with the destination airport. This is a multi-hop spatial reasoning failure—the model correctly identifies the trip but cannot trace the timeline of “last meal before departure” to the right city. 

Figure 17: LLM failure: multi-hop spatial reasoning breakdown. 

