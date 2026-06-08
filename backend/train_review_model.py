import pandas as pd
from transformers import GPT2Tokenizer, GPT2LMHeadModel, Trainer, TrainingArguments, DataCollatorForLanguageModeling
from torch.utils.data import Dataset
import torch
import os

# 准备数据集
class ReviewDataset(Dataset):
    def __init__(self, texts, tokenizer, max_length=256):
        self.tokenizer = tokenizer
        self.inputs = tokenizer(texts, truncation=True, padding='max_length', max_length=max_length, return_tensors='pt')

    def __len__(self):
        return len(self.inputs['input_ids'])

    def __getitem__(self, idx):
        return {
            'input_ids': self.inputs['input_ids'][idx],
            'attention_mask': self.inputs['attention_mask'][idx],
            'labels': self.inputs['input_ids'][idx]
        }

def train_review_model():
    # 读取CSV
    df = pd.read_csv('data/douban_reviews.csv')
    if 'content' in df.columns:
        df = df.rename(columns={'content': 'review', 'movie_title': 'prompt'})
        df['style'] = '专业影评人'
        df['prompt'] = '电影《' + df['prompt'].astype(str) + '》影评'
    # 构建训练文本：格式  [风格] 提示词\n影评
    texts = []
    for _, row in df.iterrows():
        text = f"<|{row['style']}|> {row['prompt']}\n{row['review']}"
        texts.append(text)

    # 加载tokenizer和模型
    model_name = 'distilgpt2'
    tokenizer = GPT2Tokenizer.from_pretrained(model_name)
    tokenizer.pad_token = tokenizer.eos_token
    model = GPT2LMHeadModel.from_pretrained(model_name)
    model.resize_token_embeddings(len(tokenizer))

    # 数据集
    dataset = ReviewDataset(texts, tokenizer)

    # 训练参数
    training_args = TrainingArguments(
        output_dir='./models/review_model',
        num_train_epochs=10,
        per_device_train_batch_size=4,
        save_steps=500,
        save_total_limit=2,
        logging_dir='./logs',
        logging_steps=50,
        learning_rate=5e-5,
        warmup_steps=100,
        weight_decay=0.01,
        fp16=False,  # 如有GPU可改为True
    )

    data_collator = DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=False)

    trainer = Trainer(
        model=model,
        args=training_args,
        data_collator=data_collator,
        train_dataset=dataset,
    )

    trainer.train()
    model.save_pretrained('./models/review_model')
    tokenizer.save_pretrained('./models/review_model')
    print("模型训练完成并保存至 ./models/review_model")

if __name__ == "__main__":
    # 确保目录存在
    os.makedirs('./models', exist_ok=True)
    train_review_model()