-- PDF only: a span marked .en is English inside Arabic text. Set it as an
-- English, left-to-right run, so its parentheses and final period stay in
-- place. The site gets the same from dir="ltr" on the span.
if not FORMAT:match("latex") then
  return {}
end

function Span(el)
  if el.classes:includes("en") then
    local out = { pandoc.RawInline("latex", "\\babelsublr{\\foreignlanguage{english}{") }
    for _, x in ipairs(el.content) do
      table.insert(out, x)
    end
    table.insert(out, pandoc.RawInline("latex", "}}"))
    return out
  end
end

-- A list of references in APA style: English paragraphs, left to right,
-- left-aligned, each with a hanging indent. A list gives the hanging indent;
-- \hangindent alone lands on the wrong side after the switch from Arabic.
function Div(el)
  if el.classes:includes("apa-refs") then
    local out = { pandoc.RawBlock("latex",
      "\\begin{otherlanguage}{english}\\begin{list}{}{\\setlength{\\leftmargin}{2em}" ..
      "\\setlength{\\rightmargin}{0pt}\\setlength{\\itemindent}{-2em}\\setlength{\\labelwidth}{0pt}" ..
      "\\setlength{\\labelsep}{0pt}\\setlength{\\itemsep}{3pt}\\setlength{\\topsep}{3pt}\\raggedright}") }
    for _, b in ipairs(el.content) do
      if b.t == "Para" then
        table.insert(b.content, 1, pandoc.RawInline("latex", "\\item[] "))
      end
      table.insert(out, b)
    end
    table.insert(out, pandoc.RawBlock("latex", "\\end{list}\\end{otherlanguage}"))
    return out
  end
end
