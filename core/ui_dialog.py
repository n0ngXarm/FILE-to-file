import os
import sys
import shutil
import subprocess
from html import escape
from core.notify import show_error_dialog

def show_modern_adwaita_dialog(file_info: dict, options: list, filename: str):
    """
    Shows a modern, spacious GNOME Libadwaita / GTK4 dialog with large text and buttons.
    Returns:
      (True, chosen_option) -> User selected an option and clicked Convert
      (True, None)          -> User clicked Cancel or closed the window
      (False, None)         -> Framework failed / Exception, need fallback
    """
    if not options:
        return (True, None)
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        return (False, None)
    try:
        import gi
        gi.require_version('Gtk', '4.0')
        gi.require_version('Adw', '1')
        from gi.repository import Gtk, Adw, Gio
        if not Gtk.init_check():
            return (False, None)

        selected_result = {"choice": options[0] if options else None, "confirmed": False}

        class AutoConvertApp(Adw.Application):
            def __init__(self):
                app_id = f"com.filetofile.autoconvert.p{os.getpid()}"
                super().__init__(application_id=app_id, flags=Gio.ApplicationFlags.FLAGS_NONE)

            def do_activate(self):
                try:
                    self.build_window()
                except Exception as error:
                    selected_result["error"] = error
                    self.quit()

            def build_window(self):
                win = Adw.ApplicationWindow(application=self)
                win.set_title("Smart Auto Convert")
                win.set_default_size(740, 600)
                win.set_modal(True)

                # Main vertical container
                main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
                main_box.set_margin_top(24)
                main_box.set_margin_bottom(24)
                main_box.set_margin_start(28)
                main_box.set_margin_end(28)

                # 1. Header / File Info Group
                info_group = Adw.PreferencesGroup()
                info_group.set_title("รายละเอียดไฟล์ที่เลือก")
                info_group.set_description(f"ตรวจพบ: {file_info.get('desc', 'Unknown')}")

                file_row = Adw.ActionRow()
                file_row.set_title(f"<span size='large' weight='bold'>{escape(filename)}</span>")
                file_row.set_subtitle(f"MIME Type: {escape(file_info.get('mime', 'N/A'))}")
                file_row.set_icon_name("document-properties-symbolic")
                info_group.add(file_row)
                main_box.append(info_group)

                # 2. Target Format Options Group
                opt_group = Adw.PreferencesGroup()
                opt_group.set_title("เลือกรูปแบบที่ต้องการแปลง (Target Format)")
                opt_group.set_description("คลิกเลือกฟอร์แมตผลลัพธ์ที่ต้องการ:")
                hidden = file_info.get('unavailable_formats', [])
                if hidden:
                    opt_group.set_description("แสดงเฉพาะรูปแบบที่พร้อมใช้งาน\nยังไม่พร้อม: "
                                              + ", ".join(item['format'] for item in hidden))

                first_check = None

                for i, opt in enumerate(options):
                    key, title, module, action = opt
                    row = Adw.ActionRow()
                    row.set_title(f"<span size='medium' weight='bold'>ฟอร์แมต: {escape(key.upper())}</span>")
                    row.set_subtitle(f"<span size='medium'>{escape(title)}</span>")

                    check = Gtk.CheckButton()
                    if first_check is None:
                        first_check = check
                        check.set_active(True)
                        selected_result["choice"] = opt
                    else:
                        check.set_group(first_check)

                    def make_toggled(current_opt):
                        def on_toggled(btn):
                            if btn.get_active():
                                selected_result["choice"] = current_opt
                        return on_toggled

                    check.connect("toggled", make_toggled(opt))
                    row.add_prefix(check)
                    row.set_activatable_widget(check)
                    opt_group.add(row)

                # Scrolled window in case of many options
                scroll = Gtk.ScrolledWindow()
                scroll.set_vexpand(True)
                scroll.set_child(opt_group)
                main_box.append(scroll)

                # 3. Bottom Action Buttons
                btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
                btn_box.set_halign(Gtk.Align.END)
                btn_box.set_margin_top(8)

                cancel_btn = Gtk.Button(label="ยกเลิก")
                cancel_btn.add_css_class("flat")
                cancel_btn.set_size_request(110, 48)

                def on_cancel(btn):
                    selected_result["confirmed"] = False
                    win.close()
                    self.quit()

                cancel_btn.connect("clicked", on_cancel)
                btn_box.append(cancel_btn)

                convert_btn = Gtk.Button(label="เริ่มแปลงไฟล์")
                convert_btn.add_css_class("suggested-action")
                convert_btn.add_css_class("pill")
                convert_btn.set_size_request(180, 48)

                def on_convert(btn):
                    selected_result["confirmed"] = True
                    win.close()
                    self.quit()

                convert_btn.connect("clicked", on_convert)
                btn_box.append(convert_btn)

                main_box.append(btn_box)

                win.set_content(main_box)
                win.present()

        app = AutoConvertApp()
        app.run([])
        if "error" in selected_result:
            return (False, None)

        if selected_result["confirmed"]:
            return (True, selected_result["choice"])
        else:
            return (True, None)  # User closed/canceled window deliberately

    except Exception as e:
        # Framework failed, fall back
        return (False, None)

def show_fallback_zenity_dialog(file_info: dict, options: list, filename: str):
    """
    Enlarged, spacious Zenity dialog as reliable fallback.
    """
    if not shutil.which("zenity") or not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        show_error_dialog("FILE-to-file", "ไม่สามารถเปิดหน้าต่างเลือกรูปแบบไฟล์ได้")
        return None

    cmd = [
        "zenity", "--list", "--radiolist",
        "--print-column=2",
        "--title=Smart Auto Convert",
        f"--text=\n<b><big><big>ตรวจพบ: {escape(file_info['desc'])}</big></big></b>\nไฟล์: <i><big>{escape(filename)}</big></i>\n\n<b>กรุณาเลือกรูปแบบที่ต้องการแปลง:</b>\n",
        "--column=เลือก", "--column=รหัส", "--column=รูปแบบผลลัพธ์",
        "--height=580", "--width=800"
    ]
    hidden = file_info.get('unavailable_formats', [])
    if hidden:
        text_index = next(i for i, value in enumerate(cmd) if value.startswith('--text='))
        cmd[text_index] += "\nแสดงเฉพาะรูปแบบที่พร้อมใช้งาน; ยังไม่พร้อม: " + escape(", ".join(item['format'] for item in hidden))

    for i, (key, desc, _, _) in enumerate(options):
        selected = "TRUE" if i == 0 else "FALSE"
        cmd.extend([selected, key.upper(), desc])

    try:
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        if res.returncode != 0:
            return None
        chosen_key = res.stdout.strip().lower()
        if not chosen_key:
            return None  # Canceled
        for opt in options:
            if opt[0].lower() == chosen_key:
                return opt
    except Exception:
        pass

    return None

def select_target_format(file_info: dict, options: list, filename: str):
    """
    Displays the UI dialog: prefers modern Libadwaita/GTK4, falls back to enlarged Zenity.
    """
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        raise RuntimeError("ไม่สามารถเปิดหน้าต่างเลือกรูปแบบไฟล์ได้: ไม่พบ desktop display")
    handled, choice = show_modern_adwaita_dialog(file_info, options, filename)
    if handled:
        return choice

    # If Adwaita was unavailable, use enlarged Zenity
    if not shutil.which("zenity"):
        raise RuntimeError("ไม่สามารถเปิดหน้าต่างได้ ต้องใช้ GTK4/Libadwaita หรือ Zenity")
    return show_fallback_zenity_dialog(file_info, options, filename)


def select_spreadsheet_sheet(names: list, filename: str):
    """Return a 1-based sheet index; never silently discard the other sheets."""
    if not shutil.which("zenity") or not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        raise RuntimeError("สมุดงานมีหลายชีต กรุณาระบุ --sheet ตามหมายเลข: "
                           + ", ".join(f"{i}: {name}" for i, name in enumerate(names, 1)))
    command = ["zenity", "--list", "--radiolist", "--no-markup", "--print-column=2",
               "--title=เลือกชีตสำหรับ CSV",
               f"--text=ไฟล์: {filename}\nCSV เก็บเฉพาะค่าข้อมูลของชีตที่เลือก ไม่เก็บสูตรหรือรูปแบบตาราง",
               "--column=เลือก", "--column=ลำดับ", "--column=ชื่อชีต", "--width=640", "--height=420"]
    for index, name in enumerate(names, 1):
        command += ["TRUE" if index == 1 else "FALSE", str(index), name]
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode == 1:
        return None
    if result.returncode != 0:
        raise RuntimeError("เปิดหน้าต่างเลือกชีตไม่ได้: "+result.stderr.strip())
    try:
        index = int(result.stdout.strip())
    except ValueError as error:
        raise RuntimeError("ไม่ได้รับหมายเลขชีตที่ถูกต้อง") from error
    if not 1 <= index <= len(names):
        raise RuntimeError("หมายเลขชีตที่เลือกอยู่นอกสมุดงาน")
    return index
