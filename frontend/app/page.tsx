"use client";

import { useState } from "react";

export default function Home() {

  const [prompt, setPrompt] = useState("");
  const [result, setResult] = useState<any>(null);

  const compileApp = async () => {

    const response = await fetch(
      "http://localhost:5000/compile",
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          prompt,
        }),
      }
    );

    const data = await response.json();

    setResult(data);
  };

  return (
    <main className="min-h-screen bg-slate-950 text-white p-10">

      <div className="max-w-5xl mx-auto">

        <h1 className="text-5xl font-bold text-center mb-10">
          AI Compiler System
        </h1>

        <div className="bg-slate-900 p-8 rounded-xl">

          <textarea
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            className="w-full h-40 p-4 bg-slate-800 rounded-lg"
            placeholder="Build a CRM with login, contacts, dashboard and analytics..."
          />

          <button
            onClick={compileApp}
            className="mt-4 w-full bg-blue-600 p-4 rounded-lg"
          >
            Compile Application
          </button>

        </div>

        {result && (

          <div className="mt-8 bg-slate-900 p-6 rounded-xl">

            <h2 className="text-2xl font-bold mb-4">
              Compiler Output
            </h2>

            <pre className="whitespace-pre-wrap">
              {JSON.stringify(result, null, 2)}
            </pre>

          </div>

        )}

      </div>

    </main>
  );
}