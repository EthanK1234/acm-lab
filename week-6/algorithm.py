import math
import random
from sklearn.linear_model import Ridge
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

def lime_explain(predict_fn, text, num_samples=1000, K=5, sigma=0.25):
    tokens = text.split()

    # unique words, in order
    words = []
    for token in tokens:
        if token not in words:
            words.append(token)
    num_words = len(words)

    masks = []
    sentences = []

    # make perturbed versions of the sentence
    for i in range(num_samples):
        mask = []
        for j in range(num_words):
            if i == 0:
                mask.append(1)  # first sample is the original sentence
            else:
                mask.append(random.randint(0, 1))  # 1 = keep word, 0 = drop

        kept_words = []
        for token in tokens:
            j = words.index(token)
            if mask[j] == 1:
                kept_words.append(token)
        masks.append(mask)
        sentences.append(" ".join(kept_words))

    # ask  black-box model to predict each sentence
    predictions = predict_fn(sentences)

    # give each sample a weight (closer to original = higher)
    weights = []
    for mask in masks:
        fraction_kept = sum(mask) / num_words
        distance = 1 - math.sqrt(fraction_kept)
        weight = math.exp(-(distance ** 2) / (sigma ** 2))
        weights.append(weight)

    # fit a simple linear model on (mask -> prediction)
    simple_model = Ridge(alpha=1.0)
    simple_model.fit(masks, predictions, sample_weight=weights)
    word_weights = simple_model.coef_

    # pick the K words with the largest effect
    pairs = []
    for j in range(num_words):
        pairs.append((words[j], word_weights[j]))

    def strength(pair):
        return abs(pair[1])

    pairs.sort(key=strength, reverse=True)

    explanation = []
    for word, weight in pairs[:K]:
        explanation.append((word, round(float(weight), 3)))

    return explanation



train = ["great movie loved it", "awful boring film", "loved the acting",
         "terrible plot boring", "great fun", "awful waste of time"]
labels = [1, 0, 1, 0, 1, 0]
clf = make_pipeline(CountVectorizer(), LogisticRegression())
clf.fit(train, labels)

def predict_positive(sentences):
    probabilities = clf.predict_proba(sentences)
    positive = []
    for row in probabilities:
        positive.append(row[1])
    return positive

result = lime_explain(predict_positive, "the acting was great but the plot was boring")
print(result)