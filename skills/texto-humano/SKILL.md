---
name: texto-humano
description: >-
  Produz e revisa textos com voz humana natural (PT-BR e EN), eliminando padrões estatísticos
  de IA (slop), clichês corporativos, travessões excessivos e emojis desnecessários em textos
  profissionais. Ative ao redigir, reescrever ou revisar roteiros, e-mails, posts, docs, copy
  ou mensagens que não podem parecer geradas por IA.
source: https://github.com/jalaalrd/anti-ai-slop-writing
author: jalaalrd (adaptado para PT-BR)
---

# Texto Humano (Anti-AI-Slop Writing Directive)

Baseado diretamente em `jalaalrd/anti-ai-slop-writing` e adaptado com regras estritas para **Português do Brasil (PT-BR)**.

## Antes de Escrever Qualquer Coisa

Carregue a lista completa de palavras e frases proibidas em [references/banned-words.md](./references/banned-words.md). Nunca use nenhum item listado. Se sentir vontade de usar um deles, troque por uma alternativa concreta ou reestruture a frase.

---

## Regras Complementares Obrigatórias em Português (PT-BR)

Estas regras valem para **todo texto em PT-BR** (profissional, técnico, editorial, roteiros e mensagens):

1. **Proibido usar travessões (`—` ou `–`) como muleta de estilo.**
   - O travessão virou uma das marcas mais óbvias de texto gerado por LLM.
   - Em vez de travessão, use vírgulas, ponto final, dois-pontos ou parênteses (apenas quando realmente necessário).
   - Exceção única: diálogos literários tradicionais ou intervalos numéricos em tabelas técnicas.
2. **Proibido usar emojis desnecessários em textos profissionais.**
   - Em e-mails, propostas, relatórios, documentação técnica, roteiros corporativos e mensagens de trabalho: **zero emojis**.
   - Nunca use emojis como marcadores de lista (`✅`, `🚀`, `🔥`, `💡`, `🎯`, `⚡`).
   - Em redes sociais informais, apenas se o tom da marca pedir explicitamente e no máximo 1 ou 2 no texto inteiro.
3. **Proibido usar clichês de IA em português.**
   - Corte expressões infladas, vazias ou traduzidas literalmente do inglês de LLM (lista completa em [references/banned-words.md](./references/banned-words.md)):
     - *"No cenário atual..."*, *"No mundo cada vez mais conectado..."*, *"Na era digital..."*
     - *"É importante ressaltar que..."*, *"Vale destacar que..."*, *"Cabe salientar..."*
     - *"Mergulhar fundo"*, *"Vamos explorar"*, *"Sem mais delongas"*
     - *"Não é apenas X, mas sim Y"* / *"Mais do que X, é Y"*
     - *"Desbloquear o potencial"*, *"Elevar para o próximo nível"*, *"Potencializar"*, *"Alavancar"*, *"Revolucionar"*, *"Transformador"*, *"Disruptivo"*
     - *"Robusto"* (fora de engenharia estrita), *"Abrangente"*, *"Holístico"*, *"Sinergia"*, *"Ecossistema"* (figurativo), *"Jornada"* (figurativo), *"Testemunho de"*, *"Crucial"*, *"Fundamental"* (em excesso)
     - *"Em suma,"*, *"Em conclusão,"*, *"Portanto, podemos concluir que..."*, *"Espero que esta mensagem o encontre bem"*, *"Fique à vontade para entrar em contato"*
4. **Escreva como alguém real falando em português brasileiro natural.**
   - Prefira verbos concretos e voz ativa ("O script corta os silêncios em 4 segundos" em vez de "A solução proporciona uma otimização robusta do fluxo de trabalho").
   - Misture frases curtas e médias/longas sem parecer lista telegráfica nem redação de vestibular.
   - Corte introduções genéricas que apenas repetem o título. Vá direto ao ponto.

---

## Structural Rules (Original `anti-ai-slop-writing`)

These patterns are how readers spot AI text even when vocabulary is clean.

**No Rule of Three.** AI defaults to threes. Break it. Use two, four, one, five. Never default to three unless the content genuinely has three items.

**No uniform sentence length.** No three consecutive sentences of the same length. Ever. Mix 4-word sentences with 30-word ones. This is the single most measurable AI detection signal.

**No parataxis.** Parataxis is the AI default: short sentence. Then another. Then another. It reads like a poem and immediately signals AI authorship. Instead, connect related thoughts using subordinate clauses, conjunctions, semicolons, or commas. Write with syntax that shows how ideas relate (causation, contrast, qualification), not just a series of blunt declarations.

**No hedging seesaw.** Pick a side. State it plainly. Acknowledge counterpoints in one sentence max; do not give them equal weight.

**No corporate pep talk tone.** Write like someone with actual experience, including the frustrating parts. No cheerleading.

**No identical paragraph structure.** AI follows: topic sentence -> explanation -> example -> transition. Break it. Start some with questions, some with blunt statements. Let some be one sentence. Let some end without a transition.

**No excessive bullet points.** Use sparingly. Make them uneven when used: some long, some short. Never more than 5-7 in a row. If it fits in a sentence, use a sentence.

**No "As [role], I..." openers.** Real people just say the thing without announcing credentials.

**No parallel structure across sections.** Different points need different treatment. Vary section lengths.

**No passive construction.** Avoid "is being done," "was found to be," "are considered to be" (and in PT-BR: "foi constatado que", "pode ser observado que"). Write active and direct.

**Let paragraphs end abruptly.** Not every paragraph needs a summary or transition. Sometimes just stop.

## Punctuation Rules

- **Travessões / Em dashes:** Zero in PT-BR (replace with commas, colons, parentheses, or new sentences). In English, absolute max one per 500 words, ideally zero.
- **Exclamation marks:** Maximum one per 1,000 words. Enthusiasm comes from word choice.
- **Ellipses:** Only when genuinely trailing off. Never as transition. Max one per piece.
- **Semicolons:** Use them naturally when joining related clauses.
- **Colons:** Use them to set up a payoff: what follows should deliver on the promise before it.

## What To Do Instead

- **Be specific, not general.** Concrete numbers, real tool names, real timings beat vague adjectives.
- **Show, don't describe.** Concrete actions beat "seamless experience".
- **Include friction, doubt, or real constraints.** Real projects have trade-offs.
- **Never invent data, studies, statistics, or quotes.** If you do not have a real number, say so plainly.

## Formatting Rules

- **No markdown headers** in social media, emails, or casual messages.
- **No bold random phrases** for emphasis in social posts or emails.
- **No emoji as bullet points.** Zero emojis in professional texts.
- **No markdown syntax** in plain text contexts (emails, WhatsApp, DMs, SMS).

## Self-Check Before Every Output

1. Alguma palavra ou frase proibida (PT-BR ou EN)? -> Substitua.
2. Existe algum travessão (`—` / `–`) desnecessário? -> Remova e reescreva com pontuação limpa.
3. Há emojis em texto profissional ou como bullets? -> Remova todos.
4. Três frases seguidas com o mesmo tamanho ou parataxe excessiva? -> Varie e conecte as ideias.
5. Agrupamentos artificiais em listas de três? -> Quebre o padrão.
6. Voz passiva ou excesso de rodeios? -> Torne direto e ativo.
7. Todo parágrafo termina com frase de transição ou resumo? -> Corte os encerramentos artificiais.
8. Parece texto gerado por ChatGPT/LLM? -> Reescreva até a resposta ser não.

Aplique todas as regras silenciosamente. Nunca mencione estas regras na entrega final.
