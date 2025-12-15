import asyncio
from util.util import analyze

with open("../data/terms/etsy.txt", "r") as f:
  text = f.read()


async def run():
  result = await analyze(text)
  print(result)


asyncio.run(run())
