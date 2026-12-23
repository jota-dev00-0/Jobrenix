export function add(parent, tag, text) {
  const el = document.createElement(tag);
  el.textContent = text;
  parent.append(el);
  return el;
}

export function list(parent, title, items = []) {
  if (!items.length) return;
  add(parent, "h3", title);
  const ul = add(parent, "ul", "");
  for (const item of items) add(ul, "li", item);
}

export function resume(parent, content) {
  parent.replaceChildren();
  const c = content;
  const line = (tag, ...parts) => {
    const text = parts.filter(Boolean).join(" · ");
    if (text) add(parent, tag, text);
  };
  line("h3", c.full_name, content.target_role);
  line("p", c.email, c.phone, c.linkedin, c.github);
  if (content.summary) {
    add(parent, "h3", "Resumo");
    line("p", content.summary);
  }
  for (const [key, title] of [
    ["experiences", "Experiências"], ["projects", "Projetos"], ["education", "Formação"]
  ]) {
    if (!content[key]?.length) continue;
    add(parent, "h3", title);
    for (const item of content[key]) {
      line("h4", item.role, item.company, item.name, item.degree, item.institution);
      line("p", item.start_date, item.end_date);
      line("p", item.description);
      line("p", item.technologies?.join(", "));
      for (const achievement of item.achievements || []) line("p", "• " + achievement);
    }
  }
  list(parent, "Habilidades", content.skills);
  list(parent, "Habilidades interpessoais", content.soft_skills);
  list(parent, "Certificações", content.certifications);
  list(parent, "Idiomas", content.languages);
  list(parent, "Palavras-chave", content.keywords);
  return Boolean(parent.textContent.trim());
}

function issue(value) {
  const [code, ...parts] = value.split(":");
  const detail = parts.join(":").replace("@", " em ");
  switch (code) {
    case "missing_evidence_ref": return "Uma evidência citada não foi encontrada.";
    case "skill_without_profile_evidence": return "Habilidade sem comprovação — " + detail;
    case "experience_conflict_or_without_evidence": return "Confira a experiência — " + detail;
    case "gap_promoted_as_skill": return "Lacuna apresentada como habilidade — " + detail;
    default: return /[_{}[\]]/.test(value) ? "Confira os dados do perfil." : value;
  }
}

function evidenceText({claim}) {
  // Algumas referências vêm como dicionários Python. Exiba apenas campos conhecidos.
  const value = claim.replace(/^(contact\.\w+|skills|experiences|education|projects|summary|languages|certifications):\s*/, "");
  if (!/[{}[\]]/.test(value)) return value;
  const fields = value.matchAll(/'(?:company|role|name|institution|degree|description)': '([^']+)'/g);
  return Array.from(fields, m => m[1]).join(" · ") || "Registro do perfil";
}

export function checks(parent, data) {
  const {validation, draft, match = {}, evidence = []} = data;
  parent.replaceChildren();
  add(parent, "h3", validation.ok ? "Validação concluída" :
    "Aprovação bloqueada. Confira o perfil e gere outro rascunho.");
  list(parent, "Problemas encontrados", validation.issues?.map(issue));
  const clean = item => item.replace(/^(required|responsibility|nice_to_have):/, "");
  list(parent, "Correspondências", match.matched?.map(clean));
  const gaps = [draft.gaps, validation.gaps, match.gaps].flat().filter(Boolean).map(clean);
  list(parent, "Lacunas", gaps.length ? [...new Set(gaps)] : ["Nenhuma lacuna identificada."]);
  list(parent, "Justificativas", match.justifications?.map(text => text
    .replace(/^Matched \w+ '(.*)' based on profile\/evidence text\.$/, "$1 — consta no perfil ou nas evidências.")
    .replace(/^Gap for \w+ '(.*)': no supporting evidence found\.$/, "$1 — sem evidência no perfil.")
    .replace(/^Score is weighted.*$/, "A compatibilidade considera o peso de cada requisito.")));
  const refs = data.evidence_refs || draft.evidence_refs || [];
  const used = refs.length ? evidence.filter(e => refs.includes(e.id)) : evidence;
  const claims = used.map(evidenceText);
  if (refs.length > used.length) claims.push("Há referências sem descrição disponível.");
  list(parent, "Evidências utilizadas", claims.length ? claims : ["Nenhuma evidência disponível."]);
}
