extends RefCounted

# The delivery uniform uses the archive's copper and teal palette.
static func nico_sprite() -> Image:
	var pixels := [
		"........................",
		".........KKKKK..........",
		".......KKOOOOOKK........",
		"......KOOHHOOOOOK.......",
		".....KOHHOOOOOOOOK......",
		".....KOHOKKKKOOOOK......",
		"....KOHOKHHHHKOOOK......",
		"....KOOHHHHHSSKOOOK.....",
		"....KOOHHHSSSSKOOOK.....",
		"....KOSHHSWESSSKOOK.....",
		"....KOSSSSSESSSKOOK.....",
		".....KOSSSSSSSSKOK......",
		".....KOKSSSDSKKOOK......",
		"......KKKSSSKKKKK.......",
		".......KGGGGGKK.........",
		"......KTTTGGGTK.........",
		".....KTTTDTGTTTK........",
		"....KTTTDDTTTTTK.KKK....",
		"....KTTKDDTTTKTSKLLLK...",
		"....KTTKDTBTTKSSKLYLK...",
		".....KKTTTBTTTK.KLLLK...",
		"......KTTTBTTTK.KKKKK...",
		"......KTBTTTTTK.........",
		"......KKKKKKKKK.........",
		".......KPPKPPK..........",
		".......KPPKPPK..........",
		".......KPPKPPK..........",
		"......KBBKKBBBK.........",
		"......KKK..KKKK.........",
		"........................",
	]
	var palette := {
		"K": Color("#162134"), "O": Color("#b95539"), "H": Color("#432c30"),
		"S": Color("#ca8a6b"), "D": Color("#94604f"), "W": Color("#f9e6cd"),
		"E": Color("#29545d"), "G": Color("#f2bb78"), "T": Color("#2f7780"),
		"B": Color("#234452"), "P": Color("#3e5169"), "L": Color("#86dbc5"),
		"Y": Color("#f5ffe2"),
	}
	var image := Image.create(24,pixels.size(),false,Image.FORMAT_RGBA8)
	for y in range(pixels.size()):
		for x in range(pixels[y].length()):
			var color: String = pixels[y][x]
			if palette.has(color):
				image.set_pixel(x,y,palette[color])
	return image
