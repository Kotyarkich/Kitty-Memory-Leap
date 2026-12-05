extends RefCounted

# Copper ears, amber eyes and a teal delivery scarf distinguish the courier at game scale.
static func nico_sprite() -> Image:
	const PIXELS := [
		"........................",
		"....XX.........XX.......",
		"...XRRX.......XRRX......",
		"...XSRRX.....XRSRX......",
		"...XSSRRXXXXXRRSSX......",
		"...XSRRRRRRRRRRRSX......",
		"..XRRRRRRRRRRRRRRRX.....",
		"..XRRTRRTRRRTRRTRRX.....",
		"..XRRTRRTRRRTRRTRRX.....",
		"..XRRRRRRWRRRRRRRRX.....",
		"...XRWWWWWWWWWWSRX......",
		"....XWWWNWNWWWXX........",
		".....XXXXXXXXX..........",
		"....XBAAAAAAAX..........",
		"..XXAAAAAAAABX......XX..",
		"..XABXXBBBBBXX.....XRRX.",
		"..XXX..XRRRRSX....XRRRX.",
		".......XWRRRRX...XRRXX..",
		".......XWRRRRX.XXRRX....",
		"......XWWRSSRXXRRXX.....",
		"......XWWSRSSRRXX.......",
		"......XWWXWSXXXX........",
		"......XXXXXXX...........",
		"........................",
	]
	const PALETTE := {"X":"#161c30","R":"#ce8259","S":"#9e4c41","W":"#f1ddaa","T":"#231f36",
		"N":"#642b37","A":"#69daca","B":"#286f7d"}
	var image := Image.create(24,PIXELS.size(),false,Image.FORMAT_RGBA8)
	for y in range(PIXELS.size()):
		for x in range(PIXELS[y].length()):
			var pixel: String = PIXELS[y][x]
			if PALETTE.has(pixel):
				image.set_pixel(x,y,Color(PALETTE[pixel]))
	for eye in [7,13]:
		image.set_pixel(eye,8,Color("#ffd56f"))
	return image

static func guardian_sprite(drone: bool) -> Image:
	var image := Image.create(38,30,false,Image.FORMAT_RGBA8)
	var ink := Color("#18202b")
	var shell := Color("#7d597e") if drone else Color("#887260")
	var metal := Color("#dd9bb2") if drone else Color("#dabb8c")
	var light := Color("#ff6688") if drone else Color("#ffd778")
	if drone:
		image.fill_rect(Rect2i(12,5,14,19),ink)
		image.fill_rect(Rect2i(10,8,18,12),ink)
		for x in [1,28]:
			image.fill_rect(Rect2i(x,11,9,6),ink)
			image.fill_rect(Rect2i(x+1,12,7,3),metal)
			image.fill_rect(Rect2i(x+3,17,3,3),light)
		image.fill_rect(Rect2i(12,9,14,10),shell)
		image.fill_rect(Rect2i(15,11,8,5),metal)
		image.fill_rect(Rect2i(17,12,4,3),light)
		image.fill_rect(Rect2i(16,24,6,3),light)
	else:
		for y in range(3,28):
			var inset := absi(15-y)/3
			image.fill_rect(Rect2i(5+inset,y,28-inset*2,1),ink)
			image.fill_rect(Rect2i(7+inset,y,24-inset*2,1),shell if y%5 else metal)
		for x in [2,31]:
			image.fill_rect(Rect2i(x,11,5,10),ink)
			image.fill_rect(Rect2i(x+1,12,3,8),metal)
		image.fill_rect(Rect2i(11,10,16,10),ink)
		image.fill_rect(Rect2i(14,12,10,6),metal)
		image.fill_rect(Rect2i(17,13,4,4),light)
		image.fill_rect(Rect2i(18,4,2,5),metal)
	return image

static func warden_sprite() -> Image:
	var image := Image.create(42,30,false,Image.FORMAT_RGBA8)
	var outline := Color("#1a132a")
	var violet := Color("#6d568e")
	var silver := Color("#b5a4cb")
	var glow := Color("#fb83df")
	for row in range(2,26):
		var width := 16 - absi(14-row)
		image.fill_rect(Rect2i(21-width,row,width*2,1),outline)
		if width > 2:
			image.fill_rect(Rect2i(23-width,row,width*2-4,1),violet if row%4 else silver)
	for side: int in [-1,1]:
		for row in range(7):
			var x := 21+side*(17-row)
			image.fill_rect(Rect2i(x-2,2+row,4,7),outline)
			image.fill_rect(Rect2i(x-1,3+row,2,5),silver)
		image.fill_rect(Rect2i(21+side*12-1,15,2,5),glow)
	image.fill_rect(Rect2i(15,10,12,10),outline)
	image.fill_rect(Rect2i(17,12,8,6),glow)
	image.fill_rect(Rect2i(20,12,2,6),Color("#fdf1dd"))
	image.fill_rect(Rect2i(19,25,4,4),silver)
	return image
