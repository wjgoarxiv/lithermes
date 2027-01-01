-- The hermes --tui chats of this window. In each of them the LitHermes goal card keeps a small file about its chat in
-- <Hermes home>/lithermes/tern-panes/<pane>.json (lit-card.mjs), and Hermes itself writes a mark into the pane's title:
-- it waits, it works or it is ready. Once a second this half puts the two together; rows.luau draws what comes out.
local tern = require("tern")
local wsl = require("./wsl")

local MINUTE = 60 * 1000
local DAY = 24 * 60 * MINUTE
local HELPER_LIMIT = 120 * MINUTE -- a helper that seems to run longer ended without a word
local NEARLY_FULL = 80 -- percent of the context
local LATER = 2000 -- a command that began this much after the chat's own program is another one
local SIGNS = { ["⚠"] = "waiting", ["⏳"] = "working", ["✓"] = "idle" }
local STATES = { waiting = true, working = true, failed = true, idle = true }
local RANK = { waiting = 1, failed = 2, finished = 3, working = 4, resting = 5 }
local SAYS = {
	waiting = "waits for you",
	failed = "stopped before it was done",
	finished = "finished",
	working = "works",
	resting = "rests",
}

local function now(): number
	return os.time() * 1000
end

local function words(value): string?
	return if type(value) == "string" and value ~= "" then value else nil
end

local function number(value): number?
	return if type(value) == "number" then value else nil
end

-- What has to last over a reload: the folded heading, and per pane since when its chat stands like this and which end
-- the user has seen. Where Tern's store cannot be used it lasts until the reload.
local memory: { [string]: any } = {}

local function recall(key: string): any
	if memory[key] ~= nil then
		return memory[key]
	end
	local ok, value = pcall(tern.kv.get, key)
	return if ok then value else nil
end

local function keep(key: string, value: any)
	memory[key] = if pcall(tern.kv.set, key, value) then nil else value
end

local function marks(): { [string]: any }
	local all = recall("chats")
	return if type(all) == "table" then all else {}
end

--- The usual homes of Hermes on this computer, as the card itself finds them.
local function usual(): { string }
	local windows = tern.runtime.os == "windows"
	local found = {}
	local function add(path: string)
		if not table.find(found, path) then
			table.insert(found, path)
		end
	end
	local named = words(tern.getenv("HERMES_HOME"))
	if named then
		add(named)
	end
	local user = words(tern.getenv(if windows then "USERPROFILE" else "HOME"))
	if user then
		add(user .. "/.hermes")
	end
	local data = windows and words(tern.getenv("LOCALAPPDATA"))
	if data then
		add(data .. "/hermes")
	end
	return found
end

--- The data folders of Hermes: the homes, and the profiles in them.
local function homes(): { string }
	local found = {}
	for _, home in wsl.homes or usual() do
		table.insert(found, home)
	end
	for _, home in table.clone(found) do
		local ok, names = pcall(tern.fs.list, home .. "/profiles")
		for _, name in if ok then names else {} do
			local profile = home .. "/profiles/" .. name
			if not table.find(found, profile) then
				table.insert(found, profile)
			end
		end
	end
	return found
end

local folders: { string } = {}

--- A pane file as a table, or nil. Only one with our own version number in it is ever taken away.
local function read(path: string): any
	local ok, facts = pcall(function()
		return tern.json.decode(tern.fs.read(path, 16384))
	end)
	return if ok and type(facts) == "table" and facts.v == 1 then facts else nil
end

--- The newest facts for each pane. A file that nobody has written for a day goes.
local function files(): { [number]: any }
	local by = {}
	for _, home in folders do
		local folder = home .. "/lithermes/tern-panes"
		local ok, names = pcall(tern.fs.list, folder)
		for _, name in if ok then names else {} do
			local pane = tonumber(string.match(name, "^(%d+)%.json$"))
			local facts = pane and read(folder .. "/" .. name)
			local at = facts and (number(facts.at) or 0)
			if facts and now() - at > DAY then
				pcall(tern.fs.remove, folder .. "/" .. name)
			elseif facts and (not by[pane] or by[pane].at < at) then
				facts.at = at
				by[pane] = facts
			end
		end
	end
	return by
end

--- What Hermes says in the pane's title: "<mark> <name of the chat> · <model> · <folder>", the name only once it has one.
local function title(text: string): (string?, string?)
	for sign, state in SIGNS do
		if string.sub(text, 1, #sign) == sign then
			local rest = string.gsub(string.sub(text, #sign + 1), "^\u{FE0F}", "")
			local parts = string.split(string.gsub(rest, "^%s+", ""), " · ")
			return state, if #parts > 2 then table.concat(parts, " · ", 1, #parts - 2) else nil
		end
	end
	return nil, nil
end

--- Whether the chat that wrote the file is the program that runs in the pane now. `at_prompt` alone does not tell: Tern
--- reads it off the screen, and Hermes' own input line counts as a prompt, while the screen of a killed chat does not.
local function present(info, facts): boolean
	if info.exited then
		return false
	end
	local running = info.running
	local marked = title(info.title or "") ~= nil
	if not running and info.kind ~= "agent" then
		-- With a `last` command the shell tells Tern what it runs: now nothing. Any other shell tells nothing.
		return not info.last and (marked or not info.at_prompt)
	end
	-- Tern's clock for a command can fall behind, so a `hermes` that writes its mark is taken as the chat without it.
	if info.program == "hermes" and marked then
		return true
	end
	local line = running and string.match(running.line or "", "^%s*(%S+)") or ""
	-- A chat brought back with `fg` is older than that command.
	if running and running.ms and line ~= "fg" and string.sub(line, 1, 1) ~= "%" then
		return now() - running.ms <= (number(facts.began) or 0) + LATER -- `ms` is how long it runs
	end
	return true
end

--- The state, and the question that belongs to it. The title knows best what goes on now: it also covers approvals and
--- chats without a goal. So a question from the file stands only while the chat rests on it, and what Hermes' own prompt
--- asks only while the title says that one is open.
local function standing(facts, sign: string?): (string, string?)
	local told = if STATES[facts.state] then facts.state else nil
	if sign == "waiting" then
		return "waiting", words(facts.asks)
	elseif sign == "working" then
		return "working", nil
	elseif sign == "idle" and told == "working" then
		return "idle", nil
	end
	return told or "idle", if told == "waiting" then words(facts.question) else nil
end

local function age(since: number): string
	local minutes = math.max(0, now() - since) // MINUTE
	if minutes < 1 then
		return "now"
	elseif minutes < 60 then
		return `{minutes}m`
	elseif minutes < 24 * 60 then
		return `{minutes // 60}h`
	end
	return `{minutes // (24 * 60)}d`
end

local function lineOf(state: string, question: string?, facts): string?
	if state == "waiting" then
		return question or "waits for your answer"
	elseif state == "failed" then
		return SAYS.failed
	end
	local parts = {}
	if state == "finished" then
		table.insert(parts, "finished")
	elseif state == "working" then
		table.insert(parts, words(facts.stage) or words(facts.route) or "works")
	end
	local total = number(facts.total) or 0
	if total > 0 then
		table.insert(parts, `{number(facts.done) or 0}/{total} proven`)
	end
	return if #parts > 0 then table.concat(parts, ", ") else nil
end

local function helpers(facts): { string }
	local names = {}
	for _, one in if type(facts.helpers) == "table" then facts.helpers else {} do
		if type(one) == "table" and words(one.name) and now() - (number(one.since) or 0) < HELPER_LIMIT then
			table.insert(names, one.name)
		end
	end
	return names
end

local function before(a, b): boolean
	if a.state ~= b.state then
		return RANK[a.state] < RANK[b.state]
	elseif a.state == "waiting" and a.since ~= b.since then
		return a.since < b.since -- who waits longest comes first
	end
	return a.pane < b.pane
end

local function rows(cx): { any }
	local panes = cx.session:panes()
	if not wsl.awake(panes) then
		return {}
	end
	local by = files()
	local known, changed = marks(), false
	local focused = cx.session:focused()
	local front = focused and cx.session:tab_of(focused)
	local list = {}
	for _, info in panes do
		local facts = by[info.pane]
		if not facts or not present(info, facts) then
			continue
		end
		local key = tostring(info.pane)
		local sign, name = title(info.title or "")
		local state, question = standing(facts, sign)
		-- What Hermes itself asks now is younger than the question in the file.
		local since = if facts.state == state and sign ~= "waiting" then number(facts.since) else nil
		local mark = known[key]
		if type(mark) ~= "table" or mark.session ~= facts.session then
			mark = { session = facts.session, state = state, since = since or (if state == "waiting" then now() else nil) }
			changed = true
		elseif mark.state ~= state or (since and since ~= mark.since) then
			mark = { session = facts.session, state = state, since = since or now(), seen = mark.seen }
			changed = true
		end
		if state == "idle" or state == "failed" then
			if mark.since and mark.since > (mark.seen or 0) and front and cx.session:tab_of(info.pane) == front then
				mark.seen = mark.since
				changed = true
			end
			if not mark.since or mark.since <= (mark.seen or 0) then
				state = "resting"
			elseif state == "idle" then
				state = "finished"
			end
		end
		known[key] = mark
		name = name or words(facts.folder) or "chat"
		local line = lineOf(state, question, facts)
		local time = if mark.since and RANK[state] <= RANK.finished then age(mark.since) else nil
		local percent = number(facts.percent)
		local about = name .. ", " .. SAYS[state] .. (if time then ", " .. time else "")
		if line and state ~= "failed" and state ~= "finished" then
			about ..= ": " .. line
		end
		table.insert(list, {
			pane = info.pane,
			state = state,
			since = mark.since or 0,
			name = name,
			line = line,
			time = time,
			about = about,
			helpers = helpers(facts),
			full = if percent and percent >= NEARLY_FULL then `{percent}%` else nil,
			here = info.pane == focused,
		})
	end
	if changed then
		keep("chats", known)
	end
	table.sort(list, before)
	return list
end

--- Marks of panes that closed while this plugin was not there to hear it.
local function tidy(cx)
	local open, known, changed = {}, marks(), false
	for _, info in cx.session:panes() do
		open[tostring(info.pane)] = true
	end
	for key, mark in known do
		local since = type(mark) == "table" and (mark.since or mark.seen) or 0
		if not open[key] and now() - since > DAY then
			known[key] = nil
			changed = true
		end
	end
	if changed then
		keep("chats", known)
	end
end

local shown: string? = nil -- the rows on the screen, as text
local closed = false -- by the user, in this window
local resting = false -- after a fault of the whole part
local faults = 0

local show

local function press(ev, cx)
	if ev.ev == "fold" then
		keep("folded", recall("folded") ~= true)
	elseif ev.ev == "go" then
		local pane = tonumber(ev.value)
		if pane and cx.session:pane(pane) then
			cx.layout:focus(pane)
		end
	end
	show(cx)
end

local function gone(why)
	shown = nil
	if why ~= "failed" then
		closed = true
		return
	end
	faults += 1
	resting = true
	tern.timer(if faults > 1 then 10 * MINUTE else MINUTE, function()
		resting = false
	end)
	tern.timer(10 * MINUTE, function()
		faults -= 1
	end)
end

function show(cx)
	local list = rows(cx)
	if closed or resting then
		return
	elseif #list == 0 then
		if shown then
			shown = nil
			tern.ui.unmount("chats")
		end
		return
	end
	local waiting = 0
	for _, row in list do
		waiting += if row.state == "waiting" then 1 else 0
	end
	local model = { rows = list, waiting = waiting, folded = recall("folded") == true }
	local text = tern.json.encode(model)
	if text == shown then
		return
	elseif shown then
		tern.ui.update("chats", model)
	else
		tern.ui.mount("chats", { ui = "rows", slot = "sidebar.panel", model = model, event = press, closed = gone })
	end
	shown = text
end

local ticks = 0
local warned = false

local function tick(cx)
	tern.timer(1000, tick)
	if (ticks % 60 == 0 or #folders == 0) and wsl.awake(cx.session:panes()) then
		folders = homes()
		tidy(cx)
	end
	ticks += 1
	local ok, why = pcall(show, cx)
	if not ok and not warned then
		warned = true
		tern.log.warn("the list of chats could not be read", tostring(why))
	end
end
tern.timer(200, tick)

tern.on("pane_closed", function(ev, cx)
	for _, home in if wsl.awake(cx.session:panes()) then folders else {} do
		local path = `{home}/lithermes/tern-panes/{ev.pane}.json`
		if read(path) then
			pcall(tern.fs.remove, path)
		end
	end
	local known = marks()
	if known[tostring(ev.pane)] then
		known[tostring(ev.pane)] = nil
		keep("chats", known)
	end
end)

tern.command({
	id = "next",
	title = "Next chat that needs me",
	description = "Goes to the next hermes --tui chat that waits for you, stopped or finished",
	run = function(cx)
		local list = rows(cx)
		local here = 0
		for index, row in list do
			here = if row.here then index else here
		end
		for step = 1, #list do
			local row = list[(here + step - 1) % #list + 1]
			if not row.here and RANK[row.state] <= RANK.finished then
				cx.layout:focus(row.pane)
				return
			end
		end
		cx:toast("info", "No other Hermes chat needs you")
	end,
})
