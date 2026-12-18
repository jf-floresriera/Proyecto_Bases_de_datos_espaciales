-- Filtro de Quarto del Tema 01.
-- 1. Bloques no ejecutables (bash, sql): la línea "#| label: x" o "--| label: x" pasa a ser
--    el identificador del bloque y no se imprime en el documento compilado.
-- 2. Con "-M estudiantes:true" el título indica que es la versión para estudiantes.
local function etiquetar(b)
  local resto, quitadas = b.text, false
  while true do
    local clave, valor, sigue = resto:match("^[#%-]+|%s*([%w%-]+):%s*([^\n]*)\n(.*)$")
    if not clave then break end
    if clave == "label" then b.identifier = valor:gsub("%s+$", "") end
    resto, quitadas = sigue, true
  end
  if quitadas then
    b.text = resto
    return b
  end
end

local function titular(m)
  if m.estudiantes and m.title then
    m.title = pandoc.Inlines(m.title) .. pandoc.Inlines(" (versión para estudiantes)")
    m.pagetitle = pandoc.utils.stringify(m.title)
    return m
  end
end

return { { CodeBlock = etiquetar, Meta = titular } }
