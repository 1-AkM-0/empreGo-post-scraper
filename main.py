import asyncio
from fastapi import FastAPI
from pydantic import BaseModel
from google import genai
from playwright.async_api import async_playwright
import json
import re


class Prefit(BaseModel):
    job_url: str
    skills: list[str]
    source: str


class FitResponse(BaseModel):
    score: int
    skills: list[str]
    reason: str


app = FastAPI()
client = genai.Client()


@app.post("/api/fit-analysis")
async def analyse(jobUserInfo: Prefit):
    job_description = ""
    if jobUserInfo.source == "linkedin":
        job_description = await scrape_description(jobUserInfo.job_url)
    if jobUserInfo.source == "gupy":
        job_description = await scrape_gupy(jobUserInfo.job_url)
    print(job_description)

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=f"""
        Analise a compatibilidade entre o perfil do usuário e a vaga abaixo.
        Ignore localidade e nível, foque apenas na compatibilidade técnica.
        Separe requisitos obrigatórios de diferencias na sua análise.


        skills do usuário: {jobUserInfo.skills}

        Descrição da vaga:
            {job_description}

        Responda APENAS com JSON válido, sem texto adicional, no formato:
            {{"score":0-100, "skills": {{"nome_da_skill": true/false}}, "reason":"explicação curta"}}
        Apenas analise o que está na descrição da vaga e o que foi enviado.
        Nas resposta de True ou False SEMPRE responda em letras minúsculas.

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
            print("URL ATUAL: ", page.url)
            locator = page.locator('[componentkey^="JobDetails_AboutTheJob"]')
            await asyncio.sleep(3)
            content = await locator.inner_text()
            print("content: ", content)
        except Exception as e:
            raise e
        finally:
            await browser.close()
        return content


async def scrape_gupy(url: str):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        try:
            context = await browser.new_context(storage_state="session.json")
            page = await context.new_page()
            _ = await page.goto(url)
            locator = page.locator('script[id="__NEXT_DATA__"]')
            await asyncio.sleep(3)
            pageContent = await locator.inner_text()
            data = json.loads(pageContent)
            responsibilities = data["props"]["pageProps"]["job"]["responsibilities"]
            prerequisites = data["props"]["pageProps"]["job"]["prerequisites"]
            dirtyContent = f"responsabilidades: {responsibilities} \n pre-requisitos: {prerequisites}"
            content = re.sub(r"<.*?>", "", dirtyContent)
        except Exception as e:
            raise e
        finally:
            await browser.close()
        return content
