-- Colors for the book, PDF and website.
--   * Worked examples (div.ee-item with data-kind="example") sit in a shaded box.
--   * Display equations in the chapter text, outside examples and problems,
--     sit in a small framed box in the accent color.
-- Solutions appendices and the derivations appendix are left plain: they are
-- chains of calculation steps, and boxing every step hides the main formulas.

local function is_plain_file()
  local f = (quarto and quarto.doc and quarto.doc.input_file) or ""
  return f:match("solutions%-ch") or f:match("derivations")
end

local function only_display_math(para)
  if #para.content ~= 1 then return nil end
  local el = para.content[1]
  if el.t == "Math" and el.mathtype == "DisplayMath" then return el.text end
  return nil
end

local function box_equation(tex)
  if FORMAT:match("latex") then
    return pandoc.RawBlock("latex",
      "\\begin{center}\\eqbox{\\adjustbox{max width=0.9\\linewidth}{$\\displaystyle " .. tex .. "$}}\\end{center}")
  end
  return pandoc.Div({ pandoc.Para({ pandoc.Math("DisplayMath", tex) }) },
    pandoc.Attr("", { "ee-eqbox" }))
end

local function example_box(div)
  if FORMAT:match("latex") then
    local anchor = ""
    if div.identifier ~= "" then
      anchor = "\\phantomsection\\hypertarget{" .. div.identifier .. "}{}\\label{" .. div.identifier .. "}"
    end
    local out = { pandoc.RawBlock("latex", "\\begin{exbox}" .. anchor) }
    for _, b in ipairs(div.content) do table.insert(out, b) end
    table.insert(out, pandoc.RawBlock("latex", "\\end{exbox}"))
    return out
  end
  return div
end

-- PDF: a display equation wider than the line shrinks to fit instead of
-- running past the margin (long calculation lines in the solutions).
local function fit_math(el)
  if el.mathtype == "DisplayMath" then
    return pandoc.RawInline("latex", "\\eqfit{" .. el.text .. "}")
  end
end

-- Problem numbers sit in a small gold label, so 3.117 (a problem) does not
-- read like 3.10.11 (a section).
function Span(el)
  if el.classes:includes("ee-pnum") and FORMAT:match("latex") then
    -- the earlier filters may already have turned the digits into raw LaTeX,
    -- so the content is wrapped as it is, not rebuilt from its text
    local out = { pandoc.RawInline("latex", "\\eepnum{") }
    for _, x in ipairs(el.content) do table.insert(out, x) end
    table.insert(out, pandoc.RawInline("latex", "}"))
    return out
  end
end

-- An unnumbered heading inside a chapter would put its own name in the
-- running head ("المراجع" over a page of problems); put the chapter back.
local chap_mark = nil
function Header(el)
  if not FORMAT:match("latex") then return nil end
  if el.level == 1 then
    local t = pandoc.utils.stringify(el):gsub("([%%&#_{}$])", "\\%1")
    if el.classes:includes("unnumbered") then
      chap_mark = "\\markright{" .. t .. "}"
    else
      chap_mark = "\\markright{\\thechapter.\\enskip " .. t .. "}"
    end
  elseif el.classes:includes("unnumbered") and chap_mark then
    -- the right head takes the first mark on the page, so the chapter goes
    -- before the heading's own mark, and again after it for the next page
    return { pandoc.RawBlock("latex", chap_mark), el, pandoc.RawBlock("latex", chap_mark) }
  end
end

function Pandoc(doc)
  -- The PDF book is one document, so the current chapter comes from its heading;
  -- the website renders one file at a time, so the file name decides there.
  local plain = is_plain_file()
  local blocks = {}
  for _, b in ipairs(doc.blocks) do
    if b.t == "Header" and b.level == 1 then
      plain = is_plain_file() or b.identifier:match("^sec%-sol") ~= nil or b.identifier == "sec-derivations"
    end
    if b.t == "Div" and b.classes:includes("ee-item") and b.attributes["data-kind"] == "example" then
      local r = example_box(b)
      if r.t then table.insert(blocks, r) else for _, x in ipairs(r) do table.insert(blocks, x) end end
    elseif b.t == "Para" and not plain and only_display_math(b) then
      table.insert(blocks, box_equation(only_display_math(b)))
    else
      table.insert(blocks, b)
    end
  end
  doc.blocks = blocks
  if FORMAT:match("latex") then
    doc = doc:walk({ Math = fit_math })
  end
  return doc
end
