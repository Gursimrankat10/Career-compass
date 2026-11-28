import random


QUESTIONS = [
    {"id": "analysis_1", "dimension": "analytical", "prompt": "I like breaking a complicated problem into smaller parts before solving it."},
    {"id": "analysis_2", "dimension": "analytical", "prompt": "I enjoy comparing evidence and spotting patterns other people might miss."},
    {"id": "technology_1", "dimension": "technology", "prompt": "I enjoy learning how digital tools, machines, or systems work."},
    {"id": "technology_2", "dimension": "technology", "prompt": "I would like to build, configure, or improve a technical tool."},
    {"id": "creative_1", "dimension": "creative", "prompt": "I enjoy coming up with original ideas, designs, stories, or experiences."},
    {"id": "creative_2", "dimension": "creative", "prompt": "I like having room to experiment with different ways to solve a problem."},
    {"id": "people_1", "dimension": "people", "prompt": "I feel motivated when I can help another person make progress."},
    {"id": "people_2", "dimension": "people", "prompt": "I am interested in understanding what other people need and experience."},
    {"id": "detail_1", "dimension": "detail", "prompt": "I notice small errors and like checking work for accuracy."},
    {"id": "detail_2", "dimension": "detail", "prompt": "I enjoy organizing information so that it is easy to understand and use."},
    {"id": "practical_1", "dimension": "practical", "prompt": "I like hands-on work that produces something I can see or test."},
    {"id": "practical_2", "dimension": "practical", "prompt": "I would enjoy troubleshooting equipment, materials, or real-world systems."},
    {"id": "leadership_1", "dimension": "leadership", "prompt": "I am comfortable helping a group agree on a plan and next steps."},
    {"id": "leadership_2", "dimension": "leadership", "prompt": "I enjoy taking responsibility for moving a shared project forward."},
    {"id": "science_1", "dimension": "science", "prompt": "I am curious about how nature, health, or the physical world works."},
    {"id": "science_2", "dimension": "science", "prompt": "I enjoy testing an explanation against evidence or observation."},
    {"id": "communication_1", "dimension": "communication", "prompt": "I enjoy explaining a complicated idea in a clear, useful way."},
    {"id": "communication_2", "dimension": "communication", "prompt": "I like writing, presenting, listening, or creating content for an audience."},
    {"id": "organization_1", "dimension": "organization", "prompt": "I enjoy planning work and keeping track of deadlines or moving parts."},
    {"id": "organization_2", "dimension": "organization", "prompt": "I feel satisfied when I make a confusing process work more smoothly."},
    {"id": "environment_1", "dimension": "environment", "prompt": "I care about protecting the natural environment and its resources."},
    {"id": "service_1", "dimension": "service", "prompt": "I find meaning in work that improves people's wellbeing or access to support."},
    {"id": "service_2", "dimension": "service", "prompt": "I can be patient and respectful when someone needs care or guidance."},
    {"id": "independence_1", "dimension": "independence", "prompt": "I enjoy having focus time to plan and complete work independently."},
    {"id": "entrepreneurship_1", "dimension": "entrepreneurship", "prompt": "I notice unmet needs and imagine useful products or services."},
]

CAREERS = [
    {
        "id": "software-developer",
        "title": "Software Developer",
        "category": "Technology & engineering",
        "icon": "</>",
        "description": "Build useful digital products by turning problems into clear, testable code.",
        "dimensions": {"analytical": 1.0, "technology": 1.0, "creative": 0.4, "people": 0.2, "detail": 0.7, "practical": 0.3, "leadership": 0.2},
        "strengths": ["Logical problem-solving", "Curiosity about technology", "Patience with iteration"],
        "first_step": "Build a small website or automate a task that interests you.",
        "project": "Build a tiny Python program or webpage that solves one problem you personally have.",
        "source_note": "Locally curated career overview; verify training and licensing requirements in your region.",
        "roadmap": [
            {"phase": "Explore", "duration": "Week 1", "items": ["Try a beginner coding lesson", "Notice which problems you enjoy solving", "Talk to a developer about their daily work"]},
            {"phase": "Build foundations", "duration": "Weeks 2â€“4", "items": ["Learn Python basics and core programming concepts", "Practice with small exercises", "Use Git to save and track your work"]},
            {"phase": "Make a project", "duration": "Weeks 5â€“8", "items": ["Choose a useful, manageable project", "Build it in small steps", "Write a short README and ask for feedback"]},
        ],
    },
    {
        "id": "data-analyst",
        "title": "Data Analyst",
        "category": "Data & research",
        "icon": "â–¤",
        "description": "Find patterns in data and explain what they mean so teams can make better decisions.",
        "dimensions": {"analytical": 1.0, "technology": 0.6, "creative": 0.3, "people": 0.5, "detail": 0.9, "practical": 0.3, "leadership": 0.3},
        "strengths": ["Analytical thinking", "Attention to detail", "Clear communication"],
        "first_step": "Explore a public dataset and write down three questions it could answer.",
        "project": "Analyze a small public dataset and present one chart with a careful, evidence-based explanation.",
        "source_note": "Locally curated career overview; verify training and licensing requirements in your region.",
        "roadmap": [
            {"phase": "Explore", "duration": "Week 1", "items": ["Look at examples of data storytelling", "Try a small public dataset", "Write questions that interest you"]},
            {"phase": "Build foundations", "duration": "Weeks 2â€“4", "items": ["Practice spreadsheets and basic statistics", "Learn SQL fundamentals", "Create clear charts from a dataset"]},
            {"phase": "Make a project", "duration": "Weeks 5â€“8", "items": ["Choose a dataset and investigate a question", "Summarize findings in a simple dashboard", "Share a short, evidence-based recommendation"]},
        ],
    },
    {
        "id": "ux-designer",
        "title": "UX Designer",
        "category": "Design & product",
        "icon": "âœ³",
        "description": "Make websites and apps easier to understand by combining design, research, and empathy.",
        "dimensions": {"analytical": 0.5, "technology": 0.4, "creative": 1.0, "people": 0.9, "detail": 0.6, "practical": 0.3, "leadership": 0.4},
        "strengths": ["Empathy and curiosity", "Visual problem-solving", "Learning from feedback"],
        "first_step": "Ask someone to use an app you like and listen to what feels easy or confusing.",
        "project": "Sketch and test a small redesign that makes one everyday digital task easier to understand.",
        "source_note": "Locally curated career overview; verify training and licensing requirements in your region.",
        "roadmap": [
            {"phase": "Explore", "duration": "Week 1", "items": ["Notice friction in an everyday app", "Learn the basics of user-centered design", "Interview one person about a simple task"]},
            {"phase": "Build foundations", "duration": "Weeks 2â€“4", "items": ["Sketch a simple user flow", "Practice wireframing", "Learn accessibility and usability basics"]},
            {"phase": "Make a project", "duration": "Weeks 5â€“8", "items": ["Redesign one small experience", "Test your prototype with a few people", "Show how feedback shaped your final design"]},
        ],
    },
    {
        "id": "teacher",
        "title": "Teacher & Learning Facilitator",
        "category": "Education & community",
        "icon": "âœ",
        "description": "Help people build confidence and understanding through thoughtful learning experiences.",
        "dimensions": {"analytical": 0.4, "technology": 0.2, "creative": 0.5, "people": 1.0, "detail": 0.5, "practical": 0.4, "leadership": 0.6},
        "strengths": ["Patience and encouragement", "Explaining ideas clearly", "Planning for different needs"],
        "first_step": "Choose a topic you know and teach one small idea to someone else.",
        "project": "Create a short lesson for one learner, then revise it based on what they found clear.",
        "source_note": "Locally curated career overview; verify training and licensing requirements in your region.",
        "roadmap": [
            {"phase": "Explore", "duration": "Week 1", "items": ["Notice how different people learn", "Volunteer to explain a topic", "Talk to an educator about their work"]},
            {"phase": "Build foundations", "duration": "Weeks 2â€“4", "items": ["Practice breaking a topic into steps", "Explore inclusive teaching strategies", "Create a short lesson outline"]},
            {"phase": "Make a project", "duration": "Weeks 5â€“8", "items": ["Design a short lesson or learning guide", "Try it with a willing learner", "Reflect on what helped them understand"]},
        ],
    },
    {
        "id": "entrepreneur",
        "title": "Entrepreneur & Product Builder",
        "category": "Business & innovation",
        "icon": "â†—",
        "description": "Spot unmet needs, test ideas, and bring people together to build something valuable.",
        "dimensions": {"analytical": 0.5, "technology": 0.4, "creative": 0.8, "people": 0.7, "detail": 0.3, "practical": 0.7, "leadership": 1.0},
        "strengths": ["Initiative and resilience", "Creative problem-solving", "Communicating a vision"],
        "first_step": "Ask three people about a small everyday problem they wish were easier.",
        "project": "Prototype a low-cost solution to one small problem and write down what user feedback changes.",
        "source_note": "Locally curated career overview; verify training and licensing requirements in your region.",
        "roadmap": [
            {"phase": "Explore", "duration": "Week 1", "items": ["Keep a list of problems you notice", "Talk to people who experience one problem", "Learn how a small business works"]},
            {"phase": "Build foundations", "duration": "Weeks 2â€“4", "items": ["Practice testing assumptions", "Sketch5×~w¶‰Ëkºwµçh4(€€€€€€€€€€€É…¥Í”MÑ½Á%Ñ•É…Ñ¥½¸4(€€€€€€€É•ÑÕÉ¸É½Ü4(4(4)‘•˜}É•ÍÕ±Ñ}Ù…±Õ”¡Ù…±Õ”°¹…µ”°‘•™…Õ±Ğõ9½¹”¤è4(€€€¥˜¥Í¥¹ÍÑ…¹”¡Ù…±Õ”°‘¥Ğ¤è4(€€€€€€€É•ÑÕÉ¸Ù…±Õ”¹•Ğ¡¹…µ”°‘•™…Õ±Ğ¤4(€€€É•ÑÕÉ¸•Ñ…ÑÑÈ¡Ù…±Õ”°¹…µ”°‘•™…Õ±Ğ¤4(4(4)‘•˜}…Í}É½Ü¡É½Ü¤è4(€€€¥˜¥Í¥¹ÍÑ…¹”¡É½Ü°‘¥Ğ¤è4(€€€€€€€É•ÑÕÉ¸ÅI½Ü¡É½Ü¤4(4(€€€™É½´©Ì¥µÁ½ÉĞ=‰©•Ğ4(4(€€€­•åÌ€ô=‰©•Ğ¹­•åÌ¡É½Ü¤¹Ñ½}Áä ¤4(€€€É•ÑÕÉ¸ÅI½Ü¡í­•äè•Ñ…ÑÑÈ¡É½Ü°­•ä¤™½È­•ä¥¸­•åÍô¤4(4(4)‘•˜}ÑÉ…¹Í±…Ñ•}‘…Ñ…‰…Í•}•ÉÉ½È¡•ÉÉ½È¤è4(€€€µ•ÍÍ…”€ôÍÑÈ¡•ÉÉ½È¤4(€€€¥˜…¹ä 4(€€€€€€€µ…É­•È¥¸µ•ÍÍ…”¹±½İ•È ¤4(€€€€€€€™½Èµ…É­•È¥¸€ ‰½¹ÍÑÉ…¥¹Ğ™…¥±•ˆ°€‰Õ¹¥ÅÕ”½¹ÍÑÉ…¥¹Ğˆ°€‰ÁÉ¥µ…Éä­•äˆ¤4(€€€€¤è4(€€€€€€€É…¥Í”ÍÅ±¥Ñ”Ì¹%¹Ñ•É¥ÑåÉÉ½È¡µ•ÍÍ…”¤™É½´•ÉÉ½È4(€€€É…¥Í”•ÉÉ½È4(4(4)±…ÍÌÅ…Ñ…‰…Í”è4(€€€€ˆˆ‰Må¹¡É½¹½ÕÌÅÕ•Éä™……‘”½Ù•ÈÄì•… ÍÑ…Ñ•µ•¹Ğ½µµ¥ÑÌ¥¹‘•Á•¹‘•¹Ñ±ä¸ˆˆˆ4(4(€€€‘•˜}}¥¹¥Ñ}|¡Í•±˜°‰¥¹‘¥¹œ°ÉÕ¹}Íå¹Œõ9½¹”¤è4(€€€€€€€Í•±˜¹}‰¥¹‘¥¹œ€ô‰¥¹‘¥¹œ4(€€€€€€€¥˜ÉÕ¹}Íå¹Œ¥Ì9½¹”è4(€€€€€€€€€€€™É½´Áå½‘¥‘”¹™™¤¥µÁ½ÉĞÉÕ¹}Íå¹Œ4(4(€€€€€€€Í•±˜¹}ÉÕ¹}Íå¹Œ€ôÉÕ¹}Íå¹Œ4(4(€€€‘•˜•á•ÕÑ”¡Í•±˜°ÍÅ°°Á…É…µ•Ñ•ÉÌô ¤¤è4(€€€€€€€ÍÑ…Ñ•µ•¹Ğ€ôÍÅ°¹ÍÑÉ¥À ¤4(€€€€€€€¥˜ÍÑ…Ñ•µ•¹Ğ¹ÕÁÁ•È ¤¥¸€ ‰	%8ˆ°€‰	%8%55%Qˆ°€‰=55%Pˆ°€‰I=11	,ˆ¤è4(€€€€€€€€€€€É…¥Í”IÕ¹Ñ¥µ•ÉÉ½È 4(€€€€€€€€€€€€€€€€‰Ä‘½•Ì¹½ĞÍÕÁÁ½ÉĞME0ÑÉ…¹Í…Ñ¥½¸ÍÑ…Ñ•µ•¹ÑÌìÕÍ”„Ä‰…Ñ ¸ˆ4(€€€€€€€€€€€€¤4(4(€€€€€€€ÑÉäè4(€€€€€€€€€€€ÁÉ•Á…É•€ôÍ•±˜¹}‰¥¹‘¥¹œ¹ÁÉ•Á…É”¡ÍÅ°¤4(€€€€€€€€€€€¥˜Á…É…µ•Ñ•ÉÌè4(€€€€€€€€€€€€€€€ÁÉ•Á…É•€ôÁÉ•Á…É•¹‰¥¹ ©Á…É…µ•Ñ•ÉÌ¤4(€€€€€€€€€€€¥˜ÍÑ…Ñ•µ•¹ÑlèÙt¹ÕÁÁ•È ¤¥¸€ ‰M1Pˆ°€‰AI5ˆ¤½ÈÍÑ…Ñ•µ•¹ÑlèÑt¹ÕÁÁ•È ¤€ôô€‰]%Q ˆè4(€€€€€€€€€€€€€€€É•ÍÕ±Ğ€ôÍ•±˜¹}ÉÕ¹}Íå¹Œ¡ÁÉ•Á…É•¹…±° ¤¤4(€€€€€€€€€€€€€€€É½İÌ€ôm}…Í}É½Ü¡É½Ü¤™½ÈÉ½Ü¥¸}É•ÍÕ±Ñ}Ù…±Õ”¡É•ÍÕ±Ğ°€‰É•ÍÕ±ÑÌˆ°€ ¤¥t4(€€€€€€€€€€€€€€€É•ÑÕÉ¸ÅÕÉÍ½È¡É½İÌõÉ½İÌ°É½İ½Õ¹Ğõ±•¸¡É½İÌ¤¤4(4(€€€€€€€€€€€É•ÍÕ±Ğ€ôÍ•±˜¹}ÉÕ¹}Íå¹Œ¡ÁÉ•Á…É•¹ÉÕ¸ ¤¤4(€€€€€€€€€€€µ•Ñ…‘…Ñ„€ô}É•ÍÕ±Ñ}Ù…±Õ”¡É•ÍÕ±Ğ°€‰µ•Ñ„ˆ°íô¤4(€€€€€€€€€€€É•ÑÕÉ¸ÅÕÉÍ½È 4(€€€€€€€€€€€€€€€±…ÍÑÉ½İ¥õ}É•ÍÕ±Ñ}Ù…±Õ”¡µ•Ñ…‘…Ñ„°€‰±…ÍÑ}É½İ}¥ˆ¤°4(€€€€€€€€€€€€€€€É½İ½Õ¹Ğõ}É•ÍÕ±Ñ}Ù…±Õ”¡µ•Ñ…‘…Ñ„°€‰¡…¹•Ìˆ°€´Ä¤°4(€€€€€€€€€€€€¤4(€€€€€€€•á•ÁĞá•ÁÑ¥½¸…Ì•ÉÉ½Èè4(€€€€€€€€€€€}ÑÉ…¹Í±…Ñ•}‘…Ñ…‰…Í•}•ÉÉ½È¡•ÉÉ½È¤4(4(€€€‘•˜•á•ÕÑ•µ…¹ä¡Í•±˜°ÍÅ°°Á…É…µ•Ñ•É}Í•ÑÌ¤è4(€€€€€€€ÑÉäè4(€€€€€€€€€€€ÍÑ…Ñ•µ•¹ÑÌ€ôl4(€€€€€€€€€€€€€€€Í•±˜¹}‰¥¹‘¥¹œ¹ÁÉ•Á…É”¡ÍÅ°¤¹‰¥¹ ©Á…É…µ•Ñ•ÉÌ¤4(€€€€€€€€€€€€€€€™½ÈÁ…É…µ•Ñ•ÉÌ¥¸Á…É…µ•Ñ•É}Í•ÑÌ4(€€€€€€€€€€€t4(€€€€€€€€€€€¥˜¹½ĞÍÑ…Ñ•µ•¹ÑÌè4(€€€€€€€€€€€€€€€É•ÑÕÉ¸ÅÕÉÍ½È¡É½İ½Õ¹ĞôÀ¤4(€€€€€€€€€€€É•ÍÕ±ÑÌ€ôÍ•±˜¹}ÉÕ¹}Íå¹Œ¡Í•±˜¹}‰¥¹‘¥¹œ¹‰…Ñ ¡ÍÑ…Ñ•µ•¹ÑÌ¤¤4(€€€€€€€€€€€™¥¹…±}É•ÍÕ±Ğ€ôÉ•ÍÕ±ÑÍl´Åt4(€€€€€€€€€€€µ•Ñ…‘…Ñ„€ô}É•ÍÕ±Ñ}Ù…±Õ”¡™¥¹…±}É•ÍÕ±Ğ°€‰µ•Ñ„ˆ°íô¤4(€€€€€€€€€€€É•ÑÕÉ¸ÅÕÉÍ½È 4(€€€€€€€€€€€€€€€±…ÍÑÉ½İ¥õ}É•ÍÕ±Ñ}Ù…±Õ”¡µ•Ñ…‘…Ñ„°€‰±…ÍÑ}É½İ}¥ˆ¤°4(€€€€€€€€€€€€€€€É½İ½Õ¹ĞõÍÕ´ 4(€€€€€€€€€€€€€€€€€€€}É•ÍÕ±Ñ}Ù…±Õ”¡}É•ÍÕ±Ñ}Ù…±Õ”¡É•ÍÕ±Ğ°€‰µ•Ñ„ˆ°íô¤°€‰¡…¹•Ìˆ°€À¤4(€€€€€€€€€€€€€€€€€€€™½ÈÉ•ÍÕ±Ğ¥¸É•ÍÕ±ÑÌ4(€€€€€€€€€€€€€€€€¤°4(€€€€€€€€€€€€¤4(€€€€€€€•á•ÁĞá•ÁÑ¥½¸…Ì•ÉÉ½Èè4(€€€€€€€€€€€}ÑÉ…¹Í±…Ñ•}‘…Ñ…‰…Í•}•ÉÉ½È¡•ÉÉ½È¤4(4(€€€‘•˜É•…Ñ•}ÕÍ•È¡Í•±˜°•µ…¥°°‘¥ÍÁ±…å}¹…µ”°Á…ÍÍİ½É‘}¡…Í °É•…Ñ•‘}…Ğ¤è4(€€€€€€€ÑÉäè4(€€€€€€€€€€€Í•±˜¹}ÉÕ¹}Íå¹Œ 4(€€€€€€€€€€€€€€€Í•±˜¹}‰¥¹‘¥¹œ¹‰…Ñ  4(€€€€€€€€€€€€€€€€€€€l4(€€€€€€€€€€€€€€€€€€€€€€€Í•±˜¹}‰¥¹‘¥¹œ¹ÁÉ•Á…É” 4(€€€€€€€€€€€€€€€€€€€€€€€€€€€€ˆˆ‰%9MIP%9Q<ÕÍ•ÉÌ4(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€¡•µ…¥°°‘¥ÍÁ±…å}¹…µ”°Á…ÍÍİ½É‘}¡…Í °Ñ¡•µ”°É•…Ñ•‘}…Ğ¤4(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€Y1UL€ ü°€ü°€ü°€‘…É¬œ°€ü¤ˆˆˆ4(€€€€€€€€€€€€€€€€€€€€€€€€¤¹‰¥¹¡•µ…¥°°‘¥ÍÁ±…å}¹…µ”°Á…ÍÍİ½É‘}¡…Í °É•…Ñ•‘}…Ğ¤°4(€€€€€€€€€€€€€€€€€€€€€€€Í•±˜¹}‰¥¹‘¥¹œ¹ÁÉ•Á…É” 4(€€€€€€€€€€€€€€€€€€€€€€€€€€€€ˆˆ‰%9MIP%9Q<ÕÍ•É}ÁÉ½É•ÍÌ€¡ÕÍ•É}¥¤4(€€€€€€€€€€€€€€€€€€€€€€€€€€€€€€M1P¥I=4ÕÍ•ÉÌ]!I•µ…¥°€ô€üˆˆˆ4(€€€€€€€€€€€€€€€€€€€€€€€€¤¹‰¥¹¡•µ…¥°¤°4(€€€€€€€€€€€€€€€€€€€t4(€€€€€€€€€€€€€€€€¤4(€€€€€€€€€€€€¤4(€€€€€€€€€€€É½Ü€ôÍ•±˜¹•á•ÕÑ” 4(€€€€€€€€€€€€€€€€‰M1P¥I=4ÕÍ•ÉÌ]!I•µ…¥°€ô€üˆ°€¡•µ…¥°°¤4(€€€€€€€€€€€€¤¹™•Ñ¡½¹” ¤4(€€€€€€€€€€€¥˜É½Ü¥Ì9½¹”è4(€€€€€€€€€€€€€€€É…¥Í”IÕ¹Ñ¥µ•ÉÉ½È ‰Q¡”…½Õ¹Ğİ…ÌÉ•…Ñ•‰ÕĞ½Õ±¹½Ğ‰”±½…‘•¸ˆ¤4(€€€€€€€€€€€É•ÑÕÉ¸É½İl‰¥‰t4(€€€€€€€•á•ÁĞá•ÁÑ¥½¸…Ì•ÉÉ½Èè4(€€€€€€€€€€€}ÑÉ…¹Í±…Ñ•}‘…Ñ…‰…Í•}•ÉÉ½È¡•ÉÉ½È¤4(4(€€€‘•˜‘•±•Ñ•}ÕÍ•É}…½Õ¹Ğ¡Í•±˜°ÕÍ•É}¥¤è4(€€€€€€€Ñ…‰±•Ì€ô€ 4(€€€€€€€€€€€€‰…É••É}™••‘‰…¬ˆ°4(€€€€€€€€€€€€‰±•…É¹¥¹}Ñ•ÍÑÌˆ°4(€€€€€€€€€€€€‰µ•¹Ñ½É}µ•ÍÍ…•Ìˆ°4(€€€€€€€€€€€€‰‘…¥±å}Ñ…Í­}Á±…¹Ìˆ°4(€€€€€€€€€€€€‰Ñ…Í­}½µÁ±•Ñ¥½¹Ìˆ°4(€€€€€€€€€€€€‰…ÍÍ•ÍÍµ•¹ÑÌˆ°4(€€€€€€€€€€€€‰ÕÍ•É}ÁÉ½É•ÍÌˆ°4(€€€€€€€€€€€€‰ÕÍ•ÉÌˆ°4(€€€€€€€€¤4(€€€€€€€ÍÑ…Ñ•µ•¹ÑÌ€ôl4(€€€€€€€€€€€Í•±˜¹}‰¥¹‘¥¹œ¹ÁÉ•Á…É”¡˜‰1QI=4íÑ…‰±•ô]!IÕÍ•É}¥€ô€üˆ¤¹‰¥¹ 4(€€€€€€€€€€€€€€€ÕÍ•É}¥4(€€€€€€€€€€€€¤4(€€€€€€€€€€€™½ÈÑ…‰±”¥¸Ñ…‰±•Ílè´Åt4(€€€€€€€t4(€€€€€€€ÍÑ…Ñ•µ•¹ÑÌ¹…ÁÁ•¹ 4(€€€€€€€€€€€Í•±˜¹}‰¥¹‘¥¹œ¹ÁÉ•Á…É” ‰1QI=4ÕÍ•ÉÌ]!I¥€ô€üˆ¤¹‰¥¹¡ÕÍ•É}¥¤4(€€€€€€€€¤4(€€€€€€€ÑÉäè4(€€€€€€€€€€€Í•±˜¹}ÉÕ¹}Íå¹Œ¡Í•±˜¹}‰¥¹‘¥¹œ¹‰…Ñ ¡ÍÑ…Ñ•µ•¹ÑÌ¤¤4(€€€€€€€•á•ÁĞá•ÁÑ¥½¸…Ì•ÉÉ½Èè4(€€€€€€€€€€€}ÑÉ…¹Í±…Ñ•}‘…Ñ…‰…Í•}•ÉÉ½È¡•ÉÉ½È¤4(4(€€€‘•˜•á•ÕÑ•ÍÉ¥ÁĞ¡Í•±˜°}ÍÅ°¤è4(€€€€€€€É…¥Í”IÕ¹Ñ¥µ•ÉÉ½È 4(€€€€€€€€€€€€‰ÁÁ±ä±½Õ‘™±…É”ÄÍ¡•µ„¡…¹•ÌÕÍ¥¹œÑ¡”]É…¹±•Èµ¥É…Ñ¥½¸½µµ…¹¸ˆ4(€€€€€€€€¤4(4(€€€‘•˜½µµ¥Ğ¡Í•±˜¤è4(€€€€€€€€ŒÄÍÑ…Ñ•µ•¹ÑÌ½µµ¥Ğ¥¹‘¥Ù¥‘Õ…±±äìµÕ±Ñ¤µÍÑ…Ñ•µ•¹ĞİÉ¥Ñ•ÌÕÍ”‰…Ñ  ¤¸4(€€€€€€€É•ÑÕÉ¸9½¹”4(4(€€€‘•˜É½±±‰…¬¡Í•±˜¤è4(€€€€€€€É•ÑÕÉ¸9½¹”4(