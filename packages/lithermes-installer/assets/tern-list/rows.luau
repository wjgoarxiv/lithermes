-- Draws the rows that main.luau worked out. Tern runs this file on its own; `tern` is a global here.
local kit = tern.kit
local AGAIN = 60 * 1000 -- until a drawing that failed is tried once more
local FORGET = 10 * 60 * 1000 -- until a failure no longer counts
local SIGN = { waiting = "?", failed = "!", finished = "✓" }

local view = nil
local place = ""
local places = 0
local newest = nil -- the last model, also while nothing is drawn
local failures = 0
local pausing = false

--- A view that broke in the middle draws nothing any more, so every try gets a new one in a place of its own.
local function fresh(ui)
	places += 1
	place = `list{places}`
	view = kit.view()
	ui.el(place, "", "div")
end

local function chat(list, row)
	local box = kit.el(list, `pane{row.pane}`, "button", {
		class = `chat {row.state}{if row.here then " here" else ""}`,
		title = row.about,
		["aria-label"] = row.about,
		on = {
			click = function(ui)
				ui.send("rows", "go", tostring(row.pane))
			end,
		},
	})
	kit.el(box, "sign", "span", { class = "sign", text = SIGN[row.state] or "" })
	kit.el(box, "name", "span", { class = "name", text = row.name })
	if row.full then
		kit.el(box, "full", "span", { class = "full", text = `ctx {row.full}`, title = `{row.full} of the context is used` })
	end
	if row.time then
		kit.el(box, "time", "span", { class = "time", text = row.time })
	end
	if row.line then
		kit.el(box, "says", "span", { class = "says", text = row.line })
	end
	if #row.helpers > 0 then
		local names = table.concat(row.helpers, ", ")
		local many = if #row.helpers == 1 then "1 helper" else `{#row.helpers} helpers`
		kit.el(box, "crew", "span", { class = "crew", text = `{many}: {names}`, title = names })
	end
end

local function draw(ui, model)
	view.render(ui, place, nil, function(root)
		local head = kit.el(root, "head", "button", {
			class = "head",
			["aria-expanded"] = if model.folded then "false" else "true",
			on = {
				click = function(ui)
					ui.send("head", "fold", "")
				end,
			},
		})
		kit.el(head, "arrow", "span", { class = "arrow", icon = "chev-r" })
		kit.el(head, "whose", "span", { class = "whose", text = "LitHermes" })
		kit.el(head, "count", "span", {
			class = if model.waiting > 0 then "count waits" else "count",
			text = if model.waiting > 0 then `{model.waiting} waiting` else tostring(#model.rows),
		})
		if not model.folded then
			local list = kit.el(root, "chats", "div", { class = "chats" })
			for _, row in model.rows do
				chat(list, row)
			end
		end
	end)
end

--- One odd moment must not cost the list: a failed drawing is taken away and tried again after a minute, and after more
--- than one failure in ten minutes only once those are forgotten.
local function try(ui, model)
	newest = model
	if pausing or pcall(draw, ui, model) then
		return
	end
	failures += 1
	pausing = true
	pcall(ui.remove, place)
	ui.after(FORGET, function()
		failures -= 1
	end)
	ui.after(if failures > 1 then FORGET else AGAIN, function(later)
		pausing = false
		fresh(later)
		try(later, newest)
	end)
end

return {
	mount = function(ui, model)
		fresh(ui)
		try(ui, model)
	end,
	update = try,
	event = function(ui, ev)
		view.event(ui, ev)
	end,
}
