from fastapi import FastAPI
from shared.a2a.models import A2AMessage

import os

class BaseA2AAgent:

    def __init__(self, agent_name: str):

        self.agent_name = agent_name

        self.base_path = os.path.join(
            os.path.dirname(__file__), "..", "..", "agents", agent_name
        )

        self.app = FastAPI()

        self.register_routes()

    def register_routes(self):

        @self.app.post("/a2a")
        async def handle_message(message: A2AMessage):

            return await self.process_message(message)

        @self.app.get("/agent-card")
        async def agent_card():

            return {
                "name": self.agent_name,
                "skills": self.load_skills()
            }

    def load_skills(self):

        skills_path = os.path.join(self.base_path, "skills.md")

        try:

            with open(skills_path, "r") as f:
                return f.read()

        except FileNotFoundError:

            return "Skills file not available."

    async def process_message(self, message: A2AMessage):

        raise NotImplementedError