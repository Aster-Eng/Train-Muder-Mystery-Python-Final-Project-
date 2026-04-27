from math import remainder
import os
from pydoc import text
import tkinter as tk
from tkinter.font import BOLD
from PIL import Image, ImageTk
import sqlite3

# ------------------------------------------------------------------------------

class SaveSystem:
    def __init__(self):
        self.conn = sqlite3.connect("save.db")
        self.cursor = self.conn.cursor()

        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS save (
            id INTEGER PRIMARY KEY,
            room INTEGER,
            npc_index INTEGER,
            phase TEXT,
            time_left INTEGER,
            locked_door INTEGER
        )
        """)
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            note TEXT UNIQUE
        )
        """)

        self.conn.commit()



        self.rooms = {
            1: ("Engine","engine_room.png"),
            2: ("Staff Quarters","lower_living.png"),
            3: ("Dining Hall","dining_room.png"),
            4: ("Entertainment","bar_room.png"),
            5: ("Library","library_room.png"),
            6: ("VIP Rooms","vip_living.png"),
            7: ("Storage","storage_room.png"),
        }

        self.npcs = {
            1: [("Engineer", "engineer.png")],
            2: [], # there is supposed to be nobody in room 2
            3: [("Mr.Coffin","coffin.png")],
            4: [("Butler", "butler.png")],
            5: [("Mistress", "lady_npc.png")],
            6: [("Journalist","journalist.png")],
            7: []
        }

    def get_room(self, room_id):
        return self.rooms.get(room_id)

    def get_npcs(self, room_id):
        return self.npcs.get(room_id, [])

    def get_npcs_in_room(self, room_id):
        return self.get_npcs(room_id)

    def save_game(self,state,notepad,locked_door):
        self.cursor.execute("DELETE FROM save")

        self.cursor.execute("""
        INSERT INTO save (room, npc_index, phase, time_left, locked_door)
        VALUES (?, ?, ?, ?, ?)
        """, (
            state.current_room,
            state.npc_index,
            state.phase,
            state.time_left,
            int(locked_door)
        ))

        self.cursor.execute("DELETE FROM notes")
        for note in notepad.notes:
            self.cursor.execute("INSERT OR IGNORE INTO notes VALUES (?)", (note,))

        self.conn.commit()

    def load_game(self):
        self.cursor.execute("SELECT * FROM save LIMIT 1")
        data = self.cursor.fetchone()

        if not data:
            return None

        _, room, npc_index, phase, time_left, locked_door = data

        self.cursor.execute("SELECT note FROM notes")
        notes = [n[0] for n in self.cursor.fetchall()]

        return {
            "room": room,
            "npc_index": npc_index,
            "phase": phase,
            "time_left": time_left,
            "locked_door": bool(locked_door),
            "notes": notes
        }

    def delete_save():
        pass

# ---------------------------------------------------------------------------------

class GameState:
    def __init__(self, start_room):
        self.current_room = start_room
        self.npc_index = 0
        self.phase = "intro"   
        self.time_left = 100



class Notepad:
    def __init__(self):
        self.notes = set()

    def add(self, note):
        self.notes.add(note)
            
    def get_all(self):
        return list(self.notes)


class NPC:
    def __init__(self, data):
        self.name = data[0]

    def talk(self):
        return (f"{self.name}: I saw something suspicious...", "Suspicious behavior noted")


# ---------------- MAIN WINDOW ----------------

class MyWindow:
    def __init__(self, start_room, file_path, locked_door):
        self.file_path = file_path
        self.state = GameState(start_room)
        self.notepad = Notepad()
        self.save_system = SaveSystem()
        self.locked_door = locked_door

    # -------------------- MAIN UI --------------------

    def main(self):

        root = tk.Tk()
        root.title("Train Murder Mystery")

        main_frame = tk.Frame(root)
        main_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        side_frame = tk.Frame(root, bg="light gray", width=200)
        side_frame.pack(side=tk.RIGHT, fill=tk.Y)

        button_frame = tk.Frame(main_frame)
        button_frame.pack(pady=10)

        canvas = tk.Canvas(main_frame, width=890, height=490, bg="blue")
        canvas.pack()

        text_box = tk.Text(main_frame, font=("Georgia", 13),wrap="word", bg="#CBC3E3", height=7)
        text_box.pack(fill=tk.X)

        text_box.insert(
            "1.0",
            "Welcome aboard the train, Detective!"
        )
        text_box.config(state="disabled")

        # ---------------- DRAW ROOM ----------------
        def draw_room():
            canvas.delete("all")
            canvas.npc_imgs = []  # reset list every draw

            room = self.save_system.get_room(self.state.current_room)
            if not room:
                print("OOPS! THERE IS NO ROOM!")
                return

            name, photo = room
            #path = os.path.join(self.file_path, photo)
            path = f"{self.file_path}/{photo}"

            if os.path.exists(path):
                img = Image.open(path).resize((900, 500))
                canvas.img = ImageTk.PhotoImage(img)
                canvas.create_image(0, 0, anchor=tk.NW, image=canvas.img)

            # NPCs
            characters = self.save_system.get_npcs(self.state.current_room)

            for i, (npc_name, npc_photo) in enumerate(characters):
                npc_path = f"{self.file_path}/{npc_photo}"
                if os.path.exists(npc_path):
                    if npc_name == "Mr.Coffin":
                        npc_img = Image.open(npc_path).resize((308, 242))
                        npc_img = ImageTk.PhotoImage(npc_img)
                        canvas.npc_imgs.append(npc_img)
                    elif npc_name=="Engineer":
                        npc_img = Image.open(npc_path).resize((200, 200))
                        npc_img = ImageTk.PhotoImage(npc_img)
                        canvas.npc_imgs.append(npc_img)
                    else:
                        npc_img = Image.open(npc_path).resize((200, 300))
                        npc_img = ImageTk.PhotoImage(npc_img)
                        canvas.npc_imgs.append(npc_img)

                    if name=="Dining Hall" or name=="Engine" or name=="Entertainment":
                        canvas.create_image(
                            600 - ((i-1)*220), 450,
                            anchor=tk.SE,
                            image=npc_img
                        )
                    elif name=="VIP Rooms":
                        canvas.create_image(
                            100 + i * 220, 400,
                            anchor=tk.SW,
                            image=npc_img
                        )
                    else:
                        canvas.create_image(
                            50 + i * 220, 100,
                            anchor=tk.NW,
                            image=npc_img
                        )

            if characters:
                npc_names = ", ".join([name for name, _ in characters])
            else:
                npc_names = "no one"

            text_box.config(state="normal")
            text_box.delete(1.0, tk.END)
            text_box.insert(tk.END, f"You are in {name}. In this room: {npc_names}.")
            #clock_convert()
            text_box.insert(tk.END, f"\nTime left: {self.state.time_left}")
            text_box.config(state="disabled")

        # ---------------- SIDE PANEL ----------------

        def clear_side():
            for widget in side_frame.winfo_children():
                widget.destroy()

        def create_cancel():
            tk.Button(side_frame,text="CANCEL",width=15,command=clear_side).grid(row=0, column=0,padx=10, pady=10)

        # --------------------- TIME ----------------------------
        def trigger_endgame():
            text_box.config(state="normal")
            text_box.delete(1.0, tk.END)
            text_box.insert(tk.END, "Time has run out...\nWho do you accuse?")
            text_box.config(state="disabled")

        # def phase_switch():
        #     def use_time(amount=5):
        #     self.state.time_left -= amount

        #     if self.state.time_left <= 0:
        #         self.state.phase = "end"
        #         trigger_endgame()


        def use_time(amount):
            self.state.time_left -= amount

            if self.state.time_left <= 0:
                self.state.phase = "end"
                trigger_endgame()

        def clock_convert():
            total_minutes = abs(self.state.time_left - 500)
            hours = total_minutes // 60
            minutes = total_minutes%60
            hours, minutes = divmod(total_minutes,60)
            time_button.config(text=f"Time: {hours:02d}:{minutes:02d}")


        # ---------------- MOVEMENT ----------------

        def move_forward():
            if self.state.current_room > 1:
                self.state.current_room -= 1
                use_time(5)
                draw_room()
                travel_function()
            else:
                text_box.config(state="normal")
                text_box.delete(1.0, tk.END)
                text_box.insert(tk.END, f"You are already at the front of the train!")
                text_box.config(state="disabled")

        def move_back():
            if self.state.current_room == 6 and self.locked_door == True:
                text_box.config(state="normal")
                text_box.delete(1.0, tk.END)
                text_box.insert(tk.END, f"The door to the last room is locked!!")
                text_box.config(state="disabled")
            elif self.state.current_room < 7:
                self.state.current_room += 1
                use_time(5)
                draw_room()
                travel_function()
            else:
                text_box.config(state="normal")
                text_box.delete(1.0, tk.END)
                text_box.insert(tk.END, f"\nYou are already at the back of the train!")
                text_box.config(state="disabled")

        def travel_function():
            clear_side()
            create_cancel()

            tk.Button(side_frame, text="FORWARD",font=("Arial", 11), width=15, command=move_forward).grid(row=1, padx=8, pady=5)
            tk.Button(side_frame, text="BACKWARD",font=("Arial", 11), width=15, command=move_back).grid(row=2, padx=8, pady=5)

            tk.Label(side_frame, text="Train Map",font=("Arial", 15, BOLD)).grid(row=4, padx=8, pady=3)
            room_listbox = tk.Listbox(side_frame,font=("Arial", 11), width=25)
            room_listbox.grid(row=5,rowspan=3,padx=8)
            
            # self.save_system.get_room

            for room_id, (room_name, _) in self.save_system.rooms.items():
                #room_listbox.insert(tk.END, f"{room_id}: {room_name}")
                display_current = f" {room_name}"

                if room_id == 7 and self.locked_door == True:
                    display_current += "(Locked)"

                if room_id == self.state.current_room:
                    display_current += "<-- You Are Here!"
                room_listbox.insert(tk.END,display_current)

        # ---------------- SAVE / LOAD ----------------

        def save_game():
            self.save_system.save_game(self.state, self.notepad, self.locked_door)

        def load_game():
            data = self.save_system.load_game()
            if data:
                self.state.current_room = data["room"]
                self.state.phase = data["phase"]
                self.state.time_left = data["time_left"]
                self.locked_door = data["locked_door"]
                self.notepad.notes = set(data["notes"])
                draw_room()

        def options_function():
            clear_side()
            create_cancel()

            tk.Button(side_frame, text="SAVE GAME", width=15, command=save_game).grid(row=1)
            tk.Button(side_frame, text="LOAD GAME", width=15, command=load_game).grid(row=2)

        # ---------------- INTERACTION ----------------

        def talk():
            use_time(10)

            npcs = self.save_system.get_npcs(self.state.current_room)

            if not npcs:
                return

            npc = NPC(npcs[0])
            text, note = npc.talk()

            text_box.config(state="normal")
            text_box.insert(tk.END, f"\n{text}")
            text_box.config(state="disabled")

            self.notepad.add(note)


    # --------------------- PUZZLES -------------------------------------------------- 

        def unlock_door():
            text_box.config(state="normal")
            if self.locked_door == True:
                self.locked_door = False
                text_box.insert(tk.END, "\nStorage Room Has Been Unlocked!")
            else:
                text_box.insert(tk.END, "\nStorage Room Has already been unlocked!")
            text_box.config(state="disabled")

        def safe_puzzle():
            clear_side()
            create_cancel()

            puzzle_frame = tk.Frame(side_frame)
            puzzle_frame.grid(row=1,column=0,padx=8,pady=5)

            tk.Label(puzzle_frame,text="Enter Code").grid(row=0,column=0,columnspan=3)

            spin1 = tk.Spinbox(puzzle_frame, width=10,from_=0, to=9)
            spin1.grid(row=1,column=0, padx=8, pady=5)

            spin2 = tk.Spinbox(puzzle_frame, width=10,from_=0, to=9)
            spin2.grid(row=1,column=1, padx=8, pady=5)

            spin3 = tk.Spinbox(puzzle_frame, width=10,from_=0, to=9)
            spin3.grid(row=1,column=2, padx=8, pady=5)

            def check_code():
                code = spin1.get() + spin2.get() + spin3.get()
                text_box.config(state="normal")
                if code == "427": 
                    text_box.insert(tk.END, "\nSafe unlocked!\nOne truth has been revealed!")
                    use_time(10)
                else:
                    text_box.insert(tk.END, "\nWrong code! Time has been wasted!")
                    use_time(10)
                text_box.config(state="disabled")
            tk.Button(puzzle_frame, text="ENTER",font=("Arial", 11), width=15, command=check_code).grid(row=2,column=0, columnspan=3, padx=8, pady=5)
        
            
        def slider_puzzle():
            clear_side()
            create_cancel()
            #use_time(10)

            text_box.config(state="normal")
            text_box.insert(
                tk.END,
                "\nButler: Listen, I'm tired... let's play hot and cold.\n\n"
                "Pick two numbers. I'll tell you how close you are to guessing it."
            )
            text_box.config(state="disabled")

            puzzle_frame = tk.Frame(side_frame)
            puzzle_frame.grid(row=1, column=0, padx=8, pady=5)

            tk.Label(puzzle_frame, text="Enter Code").grid(row=0, column=0, columnspan=2)

            vertical_scale = tk.Scale(puzzle_frame, from_=0, to=50)
            vertical_scale.grid(row=1, column=0, padx=5)

            horizontal_scale = tk.Scale(puzzle_frame,from_=0,to=5,orient=tk.HORIZONTAL)
            horizontal_scale.grid(row=2, column=0, columnspan=2, padx=5)

            value_label = tk.Label(puzzle_frame, text="Values: 0, 0")
            value_label.grid(row=3, column=0, columnspan=2)

            temp_label = tk.Label(puzzle_frame, text="")
            temp_label.grid(row=4, column=0, columnspan=2)

            solved = {"done": False}  # mutable flag

            def update_label(val=None):
                h = horizontal_scale.get()
                v = vertical_scale.get()

                value_label.config(text=f"Values: {h}, {v}")

                target_v = 27
                target_h = 4
                if v == target_v and h == target_h:
                    temp = "YOU WIN"
                elif (v == target_v or h == target_h) and (abs(h - target_h)<=1) and (abs(v-target_v)<=5):
                    temp = "On Fire"
                elif (v == target_v or h == target_h) and (abs(h - target_h)<=2) or (abs(v-target_v)<=10):
                    temp = "Very hot"
                elif (abs(h - target_h)<=1) and (abs(v-target_v)<=5):
                    temp = "Hot"
                elif (abs(h - target_h)<=2) or (abs(v-target_v)<=10):
                    temp = "Warm"
                elif (abs(h - target_h)<=3) or (abs(v-target_v)<=20):
                    temp = "Cold"
                else:
                    temp = "very Cold"

                temp_label.config(text=temp)

                if h == 4 and v == 27 and not solved["done"]:
                    solved["done"] = True
                    use_time(10)
                    text_box.config(state="normal")
                    text_box.insert(
                        tk.END,
                        "\nButler: You win! Take this skeleton key and let me nap..."
                    )
                    text_box.config(state="disabled")
                    #clear_side()

            vertical_scale.config(command=update_label)
            horizontal_scale.config(command=update_label)
          
        def test():
            text_box.config(state="normal")
            text_box.insert(tk.END, "\nPuzzle button has been clicked!")
            text_box.config(state="disabled")
            use_time(10)

        def puzzle():
            # clear_side()
            # create_cancel()

            if self.state.current_room == 1:
                tk.Button(side_frame, text="Honk Horn",font=("Arial", 11), width=15, command=test).grid(row=3, padx=8, pady=5)
            elif self.state.current_room == 2:
                tk.Button(side_frame, text="Safe box",font=("Arial", 11), width=15, command=safe_puzzle).grid(row=3, padx=8, pady=5)
            elif self.state.current_room == 3:
                tk.Button(side_frame, text="Observe \nMr.Coffin's \nCorpse",font=("Arial", 11), width=15, command=test).grid(row=3, padx=8, pady=5)
            elif self.state.current_room == 4:
                tk.Button(side_frame, text="Go Gambling",font=("Arial", 11), width=15, command=slider_puzzle).grid(row=3, padx=8, pady=5)
            elif self.state.current_room == 5:
                tk.Button(side_frame, text="find the clue",font=("Arial", 11), width=15, command=test).grid(row=3, padx=8, pady=5)
            elif self.state.current_room == 6:
                tk.Button(side_frame, text="Unlock Storage",font=("Arial", 11), width=15, command=unlock_door).grid(row=3, padx=8, pady=5)
            else:
                tk.Label(side_frame, text="There is nothing of note here...",font=("Arial", 11), width=15).grid(row=3, padx=8, pady=5)


        def interact_function():
            clear_side()
            create_cancel()

            tk.Button(side_frame, text="INTERROGATE", width=15, command=talk).grid(row=1, padx=5)
            tk.Button(side_frame, text="INVESTIGATE", width=15, command=puzzle).grid(row=2, pady=3)

        # ---------------- TIME ----------------

        def time_function():
            clear_side()
            create_cancel()

            tk.Label(side_frame, text=f"TIME LEFT: {self.state.time_left}").grid(row=1)

        # ---------------- BUTTONS ----------------

        time_button = tk.Button(button_frame,text="TIME",font=("Arial", 11, BOLD),width=15,command= time_function).grid(row=0, column=0, padx=8)
        tk.Button(button_frame,text="NOTES",font=("Arial", 11),width=15,command=talk).grid(row=0, column=1, padx=8)
        tk.Button(button_frame,text="INTERACT",font=("Arial", 11),width=15,command=interact_function).grid(row=0, column=2, padx=8)
        tk.Button(button_frame,text="TRAVEL",font=("Arial", 11),width=15,command=travel_function).grid(row=0, column=3, padx=8)
        tk.Button(button_frame,text="OPTIONS",font=("Arial", 11),width=15,command=options_function).grid(row=0, column=4, padx=8)

        # ---------------- START ----------------

        draw_room()
        root.mainloop()


# ---------------- RUN ----------------

file_path = "C:/Users/Abbim/OneDrive/Desktop/TRAIN"

game = MyWindow(5, file_path,True)
game.main()