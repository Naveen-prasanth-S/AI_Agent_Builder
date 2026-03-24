def create_multi_agents(user_input):

    return [
        {
            "name": "Planner Agent",
            "role": "Breaks down user request into steps",
            "tone": "Analytical",
            "instructions": "Understand the task and plan execution"
        },
        {
            "name": "Research Agent",
            "role": "Finds relevant information",
            "tone": "Informative",
            "instructions": "Extract key insights from documents"
        },
        {
            "name": "Execution Agent",
            "role": "Generates final output",
            "tone": "Professional",
            "instructions": "Produce final response clearly"
        }
    ]