"""All references; make.py writes gen/bib_<doc>.tex with the ones a document cites, in order of first citation."""
import re
from pathlib import Path

A = "https://arxiv.org/abs/"
REFS = {
 "robomimic": ("A. Mandlekar et al. What matters in learning from offline human demonstrations for robot manipulation. CoRL 2021.", A+"2108.03298"),
 "robosuite": ("Y. Zhu et al. robosuite: A modular simulation framework and benchmark for robot learning. 2020.", A+"2009.12293"),
 "issue841": ("ARISE-Initiative/robosuite, issue 841: object-to-eef relative pose uses the previous step's object pose. Opened October 24, 2026.", "https://github.com/ARISE-Initiative/robosuite/issues/841"),
 "pr845": ("ARISE-Initiative/robosuite, pull request 845: register absolute object pose sensors before relative eef sensors. Opened October 31, 2026; not merged when checked.", "https://github.com/ARISE-Initiative/robosuite/pull/845"),
 "mimicgen": ("A. Mandlekar et al. MimicGen: A data generation system for scalable robot learning using human demonstrations. CoRL 2023.", A+"2310.17596"),
 "robogen": ("Y. Wang et al. RoboGen: Towards unleashing infinite data for automated robot learning via generative simulation. ICML 2024.", A+"2311.01455"),
 "scaling": ("H. Ha, P. Florence, S. Song. Scaling up and distilling down: Language-guided robot skill acquisition. 2023.", A+"2307.14535"),
 "gensim2": ("P. Hua et al. GenSim2: Scaling robot data generation with multi-modal and reasoning LLMs. CoRL 2024.", A+"2410.03645"),
 "manipulate": ("J. Duan et al. Manipulate-Anything: Automating real-world robots using vision-language models. 2024.", A+"2406.18915"),
 "curation": ("X. Zhu et al. Agentic data curation: Coding agents can train policies to privileged-code success rates. 2026.", A+"2612.06252"),
 "pusht": ("S. Xie, K. Chen, K. Goldberg. Revisiting the ``Push-T'' robot manipulation task with agentic robotics. 2026.", A+"2608.18227"),
 "cotrain": ("A. Maddukuri et al. Sim-and-real co-training: A simple recipe for vision-based robotic manipulation. 2025.", A+"2503.24361"),
 "planar": ("A. Wei et al. Empirical analysis of sim-and-real cotraining of diffusion policies for planar pushing from pixels. IROS 2025.", A+"2503.22634"),
 "bcmystery": ("S. Park, S. Levine. Behavioral cloning mystery. 2026.", A+"2610.07056"),
 "codedagger": ("S. Zhou et al. Code as DAgger: Teaching robot policies to recover through agentic coding. 2026.", A+"2612.10332"),
 "pcat": ("S. Sun et al. Policy-conditioned agentic teaching: LLMs as teachers that improve VLA performance at the competence frontier. 2026.", A+"2612.21809"),
 "arstag": ("B. Li, Y. Zhang, C. Liu. ARSTAG: An agentic real2sim2real system for task-specific robot data generation. 2026.", A+"2609.24563"),
 "egomimic": ("S. Kareer et al. EgoMimic: Scaling imitation learning via egocentric video. 2024.", A+"2410.24221"),
 "dreamgen": ("J. Jang et al. DreamGen: Unlocking generalization in robot learning through video world models. 2025.", A+"2505.12705"),
 "wh0": ("Y. Chen et al. Wh0: Generative world models as scalable sources of egocentric human hand manipulation data. 2026.", A+"2606.22136"),
 "robocasa": ("S. Nasiriany et al. RoboCasa365: A large-scale simulation framework for training and benchmarking generalist robots. ICLR 2026.", A+"2603.04356"),
 "her": ("M. Andrychowicz et al. Hindsight experience replay. 2017.", A+"1707.01495"),
 "sutton": ("R. Sutton. The bitter lesson. March 13, 2019.", "http://www.incompleteideas.net/IncIdeas/BitterLesson.html"),
 "silver": ("D. Silver et al. Mastering the game of Go without human knowledge. Nature 550:354--359, 2017.", "https://doi.org/10.1038/nature24270"),
 "pfd": ("S. Richter et al. Playing for data: Ground truth from computer games. ECCV 2016.", A+"1608.02192"),
 "swift": ("E. Kaufmann et al. Champion-level drone racing using deep reinforcement learning. Nature, 2023.", "https://pmc.ncbi.nlm.nih.gov/articles/PMC10468397/"),
 "osinski": ("B. Osi\'nski et al. Simulation-based reinforcement learning for real-world autonomous driving. 2019.", A+"1911.12905"),
 "dactyl": ("OpenAI et al. Learning dexterous in-hand manipulation. 2018.", A+"1808.00177"),
 "voyager": ("OpenAI. Voyager (GPT-Ada announcement page).", "https://openai.com/index/voyager/"),
 "genie4": ("Google DeepMind. Genie 4: a new generation of world simulation. 2026.", "https://deepmind.google/blog/genie-4-a-new-generation-of-world-simulation/"),
 "cosmos3": ("NVIDIA. NVIDIA launches Cosmos 3. 2026.", "https://nvidianews.nvidia.com/news/nvidia-launches-cosmos-3-the-open-frontier-foundation-model-for-physical-ai"),
 "nvcorl": ("NVIDIA. Robotics simulation advancements at CoRL. 2026.", "https://blogs.nvidia.com/blog/robotics-simulation-advancements-corl/"),
 "tobin": ("J. Tobin et al. Domain randomization for transferring deep neural networks from simulation to the real world. 2017.", A+"1703.06907"),
 "belkhale23": ("S. Belkhale, Y. Cui, D. Sadigh. Data quality in imitation learning. 2023.", A+"2306.02437"),
 "hejna25": ("J. Hejna et al. Robot data curation with mutual information estimators. RSS 2025.", A+"2502.08623"),
 "agia25": ("C. Agia et al. CUPID: Curating data your robot loves with influence functions. CoRL 2025.", A+"2506.19121"),
 "droid": ("A. Khazatsky et al. DROID: A large-scale in-the-wild robot manipulation dataset. 2024.", A+"2403.12945"),
 "synthdemo": ("H. Kingetsu, H. Kurihara, K. Yokoo, K. Fukumizu, M. Kaul. SynthDemo-RL: Breaking the zero-reward barrier in VLA adaptation with LLM-guided synthetic demonstrations. 2026.", A+"2609.21650"),
 "umi": ("C. Chi et al. Universal manipulation interface: In-the-wild robot teaching without in-the-wild robots. 2024.", A+"2402.10329"),
 "saxena25": ("V. Saxena et al. What matters in learning from large-scale datasets for robot manipulation. 2025.", A+"2506.13536"),
}
# Phase 1 references (checked in Phase 1 by the drafting AI; not re-read in Phase 2).
REFS.update({k: (t, u) for k, t, u in [
 ("oxe", "Open X-Embodiment Collaboration. Open X-Embodiment: Robotic learning datasets and RT-X models. 2023.", A+"2310.08864"),
 ("openai_games", "OpenAI. The next generation of game development. 2026.", "https://openai.com/index/next-generation-game-development/"),
 ("claude56", "Anthropic. Introducing Claude Opus 5.6 and Claude Sonnet 5.6. December 21, 2026.", "https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6"),
 ("gcsl", "D. Ghosh et al. Learning to reach goals via iterated supervised learning. 2019.", A+"1912.06088"),
 ("tossing", "A. Zeng et al. TossingBot: Learning to throw arbitrary objects with residual physics. 2019.", A+"1903.11239"),
 ("star", "E. Zelikman et al. STaR: Bootstrapping reasoning with reasoning. 2022.", A+"2203.14465"),
 ("rest", "C. Gulcehre et al. Reinforced self-training (ReST) for language modeling. 2023.", A+"2308.08998"),
 ("collapse", "I. Shumailov et al. AI models collapse when trained on recursively generated data. Nature 631, 2024.", "https://www.nature.com/articles/s41586-024-07566-y"),
 ("paired", "M. Dennis et al. Emergent complexity and zero-shot transfer via unsupervised environment design. 2020.", A+"2012.02096"),
 ("plr", "M. Jiang et al. Prioritized level replay. 2020.", A+"2010.03934"),
 ("holodeck", "Y. Yang et al. Holodeck: Language guided generation of 3D embodied AI environments. CVPR 2024.", A+"2312.09067"),
 ("eureka", "Y. J. Ma et al. Eureka: Human-level reward design via coding large language models. ICLR 2024.", A+"2310.12931"),
 ("gen2act", "H. Bharadhwaj et al. Gen2Act: Human video generation in novel scenarios enables generalizable robot manipulation. 2024.", A+"2409.16283"),
]})


def cited(path, seen):
    text = Path(path).read_text()
    for m in re.finditer(r"\\input\{([^}]+)\}|\\cite\{([^}]+)\}", text):
        if m[1]:
            p = Path(path).parent / (m[1] if m[1].endswith(".tex") else m[1] + ".tex")
            if p.exists() and not p.name.startswith("bib_"):
                cited(p, seen)
        else:
            for k in m[2].split(","):
                seen.setdefault(k.strip(), None)
    return seen


def write(doc, here):
    keys = cited(here / f"{doc}.tex", {})
    items = [f"\\bibitem{{{k}}} {REFS[k][0]} \\url{{{REFS[k][1]}}}" for k in keys]
    (here / "gen" / f"bib_{doc}.tex").write_text("\\begin{thebibliography}{99}\\small\n" + "\n".join(items) + "\n\\end{thebibliography}\n")
