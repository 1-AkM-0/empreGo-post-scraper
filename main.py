import asyncio
from fastapi import FastAPI
from pydantic import BaseModel
from google import genai
from playwright.async_api import async_playwright, expect
import json


class Prefit(BaseModel):
    job_url: str
    skills: list[str]


class FitResponse(BaseModel):
    score: int
    skills: list[str]
    reason: str


app = FastAPI()
client = genai.Client()


@app.post("/api/fit-analysis")
async def analyse(jobUserInfo: Prefit):

    job_description = await scrape_description(jobUserInfo.job_url)

    response = client.models.generate_content(
        model="gemini-3-flash-preview",
        contents=f"""
        Analise a compatibilidade entre o perfil do usuário e a vaga abaixo.
        Ignore localidade e nível, foque apenas na compatibilidade técnica.
        Separe requisitos obrigatórios de diferencias na sua análise.


        skills do usuário: {jobUserInfo.skills}

        Descrição da vaga:
            {job_description}

        Responda APENAS com JSON válido, sem texto adicional, no formato:
            {{"score":0-100, "skills": {{"nome_da_skill":"true/false"}}, "reason":"explicação curta"}}
        Apenas analise o que está na descrição da vaga e o que foi enviado.
            """,
    )
    raw = response.text.strip().removeprefix("```json").removesuffix("```").strip()
    data = json.loads(raw)
    return data


async def scrape_description(url: str):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        try:
            context = await browser.new_context(storage_state="session.json")
            page = await context.new_page()
            _ = await page.goto(url)
            locator = page.locator('[componentkey^="JobDetails_AboutTheJob"]')
            await asyncio.sleep(3)
            content = await locator.inner_text()
            print("content: ", content)
        except Exception as e:
            raise e
        finally:
            await browser.close()
        return content
