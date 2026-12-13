// The smallest free AI API call in Node.js.
//
//   npm install openai
//   export OPENROUTER_API_KEY=...     # free at https://openrouter.ai/keys
//   node examples/node/basic.mjs
//
// Change baseURL, apiKey and model to use any provider in providers/README.md.
import OpenAI from "openai";

const client = new OpenAI({
  baseURL: "https://openrouter.ai/api/v1",
  apiKey: process.env.OPENROUTER_API_KEY,
});

const reply = await client.chat.completions.create({
  model: "google/gemma-4-31b-it:free",
  messages: [{ role: "user", content: "Name 3 things I can build with a free LLM API." }],
});

console.log(reply.choices[0].message.content);

LLM Avatar 