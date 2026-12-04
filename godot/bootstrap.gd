extends Control

const AUTHOR := "KotyarkichDev"

func _ready() -> void:
    get_window().title = "Kitty: Memory Leap — by " + AUTHOR
    if "--smoke-test" in OS.get_cmdline_user_args():
        if not ($Credit.text.contains(AUTHOR) and get_window().title.ends_with(AUTHOR)):
            push_error("Missing author attribution")
            get_tree().quit(1)
            return
        print("Godot bootstrap scene and attribution OK")
        get_tree().quit()
        return
    await get_tree().create_timer(1.5).timeout
    $Credit.text = "Kitty: Memory Leap\nGodot migration prototype\n© " + AUTHOR
