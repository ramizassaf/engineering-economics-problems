-- In print, the solutions appendices are set in two columns (multicols).
-- A table cannot sit inside multicols (longtable refuses, and a plain
-- tabular there trips the Arabic shaper), so each table in the solutions
-- closes the columns, runs at full width, and opens them again.
function Pandoc(doc)
  if not FORMAT:match("latex") then return nil end
  -- only when the solutions were built in two columns (EE_SOL_COLUMNS=2)
  local two = false
  for _, b in ipairs(doc.blocks) do
    if b.t == "RawBlock" and b.text:find("\\begin{multicols}{2}", 1, true) then two = true break end
  end
  if not two then return nil end
  local out, in_sol = {}, false
  for _, b in ipairs(doc.blocks) do
    if b.t == "Header" and b.level == 1 then
      in_sol = (b.identifier or ""):match("^sec%-sol%-") ~= nil
    end
    if in_sol and b.t == "CodeBlock" then
      -- a narrow column: let long formulas break anywhere
      table.insert(out, pandoc.RawBlock("latex",
        "\\begin{Shaded}\\begin{Verbatim}[breaklines,breakanywhere,fontsize=\\small,formatcom={\\selectlanguage{english}\\pardir TLT\\textdir TLT}]\n"
        .. b.text .. "\n\\end{Verbatim}\n\\end{Shaded}"))
    elseif in_sol and b.t == "Table" then
      table.insert(out, pandoc.RawBlock("latex", "\\end{multicols}"))
      table.insert(out, b)
      table.insert(out, pandoc.RawBlock("latex", "\\begin{multicols}{2}"))
    else
      table.insert(out, b)
    end
  end
  doc.blocks = out
  return doc
end
