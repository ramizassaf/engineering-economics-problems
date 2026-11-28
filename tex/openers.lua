-- Chapter opening pages: after each chapter title (#sec-chN), a list of the
-- chapter's numbered sections, over a faded drawing (tools/openers.py).
--   PDF:     the list with page numbers, the drawing as the page background,
--            then a page break, so the chapter text starts on the next page.
--   Website: the same list as links, over the drawing as a band.

local function latex_of(inlines)
  local doc = pandoc.Pandoc({ pandoc.Plain(inlines) })
  return (pandoc.write(doc, "latex"):gsub("%s+$", ""))
end

local function sections(blocks, start)
  local out = {}
  for k = start + 1, #blocks do
    local b = blocks[k]
    if b.t == "Header" and b.level == 1 then break end
    if b.t == "Header" and b.level == 2 and not b.classes:includes("unnumbered") and b.identifier ~= "" then
      table.insert(out, b)
    end
  end
  return out
end

local function file_chapter()
  local f = (quarto and quarto.doc and quarto.doc.input_file) or ""
  return f:match("chapters/ch(%d+)%.qmd$")
end

function Pandoc(doc)
  local blocks, out = doc.blocks, {}
  -- the website moves the chapter title out of the body, so there the
  -- opener goes first in the page, for the chapter the file holds
  local web_num = FORMAT:match("html") and file_chapter()
  if web_num then
    local has_title = false
    for _, b in ipairs(blocks) do
      if b.t == "Header" and b.level == 1 then has_title = true end
    end
    if not has_title then
      table.insert(blocks, 1, pandoc.Header(1, {}, pandoc.Attr("sec-ch" .. tonumber(web_num), { "ee-drop" })))
    end
  end
  for k, b in ipairs(blocks) do
    if not (b.t == "Header" and b.classes:includes("ee-drop")) then table.insert(out, b) end
    local num = (b.t == "Header" and b.level == 1) and b.identifier:match("^sec%-ch(%d+)$")
    if num then
      local secs = sections(blocks, k)
      local name = string.format("opener-ch%02d", tonumber(num))
      if FORMAT:match("latex") then
        local lines = { "\\thispagestyle{empty}", "\\eeopenbg{_generated/figs/" .. name .. ".pdf}", "\\begin{eeopener}", "\\eeopenhead" }
        for _, h in ipairs(secs) do
          table.insert(lines, "\\eeopenitem{" .. h.identifier .. "}{" .. latex_of(h.content) .. "}")
        end
        table.insert(lines, "\\end{eeopener}")
        table.insert(lines, "\\clearpage")
        table.insert(out, pandoc.RawBlock("latex", table.concat(lines, "\n")))
      elseif FORMAT:match("html") then
        local items = {}
        for j, h in ipairs(secs) do
          local label = pandoc.Span({ pandoc.Str(num .. "." .. j) }, pandoc.Attr("", { "ee-open-num" }))
          local link = pandoc.Link({ label, pandoc.Space() }, "#" .. h.identifier)
          for _, x in ipairs(h.content) do table.insert(link.content, x) end
          table.insert(items, { pandoc.Plain({ link }) })
        end
        local bg = pandoc.Para({ pandoc.Image({}, "../_generated/figs/" .. name .. ".svg", "", pandoc.Attr("", { "ee-open-bg" })) })
        local head = pandoc.Para({ pandoc.Strong({ pandoc.Str("في"), pandoc.Space(), pandoc.Str("هذا"), pandoc.Space(), pandoc.Str("الفصل") }) })
        table.insert(out, pandoc.Div({ bg, head, pandoc.BulletList(items) }, pandoc.Attr("", { "ee-opener" })))
      end
    end
  end
  doc.blocks = out
  return doc
end
