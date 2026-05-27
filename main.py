import ttkbootstrap as tb
from tkinter import filedialog
from PyPDF2 import PdfReader
from langdetect import detect
from collections import Counter
import math
import threading
import re
import os
import time

from google import genai


API_KEYS = {
    "left": "AIzaSyB86A88zZsgT1Wm6fw41Hx9Bd_8uxOpnZc",
    "right": "AIzaSyAXfe3uvZ54HPNOt53SC7ZPcOQyTCromtQ"
}

MODELS = [
    "gemini-2.5-flash"
]


class App:

    def __init__(self, root):

        self.root = root

        self.root.title("PDF Similarity")

        self.root.geometry("1200x700")

        self.text1 = ""
        self.text2 = ""

        for i in range(5):
            self.root.grid_rowconfigure(i, weight=1)

        self.root.grid_rowconfigure(4, weight=5)

        self.root.grid_columnconfigure(0, weight=3)
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_columnconfigure(2, weight=3)

        self.button_left = tb.Button(
            root,
            text="Выбрать PDF",
            command=lambda: self.select_pdf("left")
        )

        self.button_right = tb.Button(
            root,
            text="Выбрать PDF",
            command=lambda: self.select_pdf("right")
        )

        self.button_left.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=5,
            pady=5
        )

        self.button_right.grid(
            row=0,
            column=2,
            sticky="nsew",
            padx=5,
            pady=5
        )

        self.label_left = tb.Label(
            root,
            text="PDF не выбран",
            anchor="center"
        )

        self.label_right = tb.Label(
            root,
            text="PDF не выбран",
            anchor="center"
        )

        self.label_left.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=5,
            pady=5
        )

        self.label_right.grid(
            row=1,
            column=2,
            sticky="nsew",
            padx=5,
            pady=5
        )

        self.compare_button = tb.Button(
            root,
            text="Сравнить",
            command=self.start_compare
        )

        self.compare_button.grid(
            row=2,
            column=0,
            columnspan=3,
            sticky="nsew",
            padx=5,
            pady=5
        )

        self.result_label = tb.Label(
            root,
            text="",
            bootstyle="info",
            anchor="center"
        )

        self.result_label.grid(
            row=3,
            column=0,
            columnspan=3,
            sticky="nsew",
            padx=5,
            pady=5
        )

        self.textbox_left = tb.Text(root, wrap="word")
        self.textbox_center = tb.Text(root, wrap="word")
        self.textbox_right = tb.Text(root, wrap="word")

        self.textbox_left.grid(
            row=4,
            column=0,
            sticky="nsew",
            padx=5,
            pady=5
        )

        self.textbox_center.grid(
            row=4,
            column=1,
            sticky="nsew",
            padx=5,
            pady=5
        )

        self.textbox_right.grid(
            row=4,
            column=2,
            sticky="nsew",
            padx=5,
            pady=5
        )

        self.textbox_center.tag_configure(
            "center",
            justify="center"
        )

    def extract_text(self, path):

        text = ""

        pages = 0

        try:

            reader = PdfReader(path)

            pages = len(reader.pages)

            for page in reader.pages:

                page_text = page.extract_text()

                if page_text:
                    text += page_text + " "

            metadata = reader.metadata

            author = "Неизвестно"

            if metadata and metadata.author:
                author = metadata.author

            return text, pages, author

        except Exception as e:

            print("PDF ERROR:", e)

            return "", 0, "Ошибка"

    def prepare_text(self, text):

        text = text.lower()

        text = text.replace("\n", " ")

        text = re.sub(r"http\S+", "", text)

        text = re.sub(r"www\S+", "", text)

        text = re.sub(r"\b\d+\b", "", text)

        text = re.sub(r"[^\w\s]", "", text)

        text = re.sub(r"\s+", " ", text)

        return text.strip()

    def split_sentences(self, text):

        sentences = re.split(
            r'(?<=[.!?])\s+',
            text
        )

        result = []

        for sentence in sentences:

            sentence = sentence.strip()

            if len(sentence) < 20:
                continue

            result.append(sentence)

        return result

    def cosine_similarity(self, text1, text2):

        words1 = text1.split()
        words2 = text2.split()

        counter1 = Counter(words1)
        counter2 = Counter(words2)

        all_words = set(counter1.keys()).union(
            set(counter2.keys())
        )

        dot_product = 0

        for word in all_words:
            dot_product += (
                counter1.get(word, 0)
                * counter2.get(word, 0)
            )

        magnitude1 = math.sqrt(
            sum(v * v for v in counter1.values())
        )

        magnitude2 = math.sqrt(
            sum(v * v for v in counter2.values())
        )

        if magnitude1 == 0 or magnitude2 == 0:
            return 0

        return dot_product / (
            magnitude1 * magnitude2
        )

    def get_client(self, side):

        key = API_KEYS[side]

        return genai.Client(api_key=key)

    def clean_with_gemini(self, text, side):

        if not text.strip():
            return ""

        prompt = f"""
Очисти текст для сравнения PDF.

Удали:
- мусор
- ссылки
- ненужный символы

разделяй предложение

Не добавляй новый текст.

Текст:
{text[:7000]}
"""

        for model in MODELS:

            try:

                client = self.get_client(side)

                response = client.models.generate_content(
                    model=model,
                    contents=prompt
                )

                if response.text:
                    return response.text

            except Exception as e:

                print(f"Gemini ERROR ({side}):", e)

                time.sleep(2)

        return text

    def select_pdf(self, side):

        path = filedialog.askopenfilename(
            title="Выберите PDF",
            filetypes=[("PDF files", "*.pdf")]
        )

        if not path:
            return

        raw_text, pages, author = self.extract_text(path)

        prepared = self.prepare_text(raw_text)

        try:
            language = detect(prepared)

        except:
            language = "Не определён"

        info = (
            f"{os.path.basename(path)}\n"
            f"Страниц: {pages}\n"
            f"Язык: {language}\n"
            f"Автор: {author}"
        )

        if side == "left":

            self.text1 = prepared

            self.label_left.config(text=info)

        else:

            self.text2 = prepared

            self.label_right.config(text=info)

    def start_compare(self):

        thread = threading.Thread(
            target=self.compare
        )

        thread.daemon = True

        thread.start()

    def compare(self):

        if not self.text1 or not self.text2:

            self.result_label.config(
                text="Выберите оба PDF"
            )

            return

        self.result_label.config(
            text="Очистка..."
        )

        clean1 = self.clean_with_gemini(
            self.text1,
            "left"
        )

        clean2 = self.clean_with_gemini(
            self.text2,
            "right"
        )

        general_similarity = self.cosine_similarity(
            clean1,
            clean2
        )

        self.result_label.config(
            text=f"Общее сходство: {round(general_similarity * 100, 2)}%"
        )

        sentences1 = self.split_sentences(clean1)

        sentences2 = self.split_sentences(clean2)

        self.textbox_left.delete("1.0", "end")
        self.textbox_center.delete("1.0", "end")
        self.textbox_right.delete("1.0", "end")

        for i, s1 in enumerate(sentences1):

            best_score = 0
            best_sentence = ""

            for s2 in sentences2:

                score = self.cosine_similarity(
                    s1,
                    s2
                )

                if score > best_score:

                    best_score = score
                    best_sentence = s2

            percent = round(best_score * 100, 2)

            self.textbox_left.insert(
                "end",
                f"{i+1}. {s1}\n\n"
            )

            self.textbox_center.insert(
                "end",
                f"{percent}%\n\n",
                "center"
            )

            self.textbox_right.insert(
                "end",
                f"{best_sentence}\n\n"
            )


if __name__ == "__main__":

    root = tb.Window(themename="cosmo")

    app = App(root)

    root.mainloop()