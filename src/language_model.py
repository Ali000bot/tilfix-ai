from collections import Counter
from math import log


def windows(seq, order):
    return zip(*(seq[i:] for i in range(order)))


class CharacterLM:
    def __init__(self, world, state=None):
        if state is not None:
            ngrams, prefixes, self.smoothing = state
            self.ngrams, self.prefixes = Counter(ngrams), Counter(prefixes)
            return
        self.ngrams = Counter()
        self.prefixes = Counter()
        alphabet = set("^$")
        for word in world:
            alphabet.update(word)
            for a, b, c in windows("^^" + word + "$", 3):
                self.ngrams[a+b+c] += 1
                self.prefixes[a+b] += 1
        self.smoothing = 0.2 * (len(alphabet) + 1)

    def state(self):
        return self.ngrams, self.prefixes, self.smoothing

    def score(self, word):
        return sum(log((self.ngrams[a+b+c] + 0.2) / (self.prefixes[a+b] + self.smoothing))
                   for a, b, c in windows("^^" + word + "$", 3)) / (len(word) + 1)


class WordLM:
    """Interpolated backoff with adaptive discount at each order."""

    def __init__(self, sentences, vocabulary, state=None):
        self.vocabulary = vocabulary
        self.unigram = Counter()
        self.bigram = Counter()
        self.trigram = Counter()
        self.one_history = Counter()
        self.two_history = Counter()
        if state is not None:
            unigrams, bigrams, trigrams = state
            self.unigram.update(unigrams)
            self.bigram.update({tuple(key.split(" ")): count for key, count in bigrams.items()})
            self.trigram.update({tuple(key.split(" ")): count for key, count in trigrams.items()})
        for sentence in sentences:
            seq = ["<s>", "<s>", *map(self.key, sentence), "</s>"]
            self.unigram.update(seq[2:])
            self.bigram.update(windows(seq[1:], 2))
            self.trigram.update(windows(seq, 3))
        for (a, _), count in self.bigram.items():
            self.one_history[a] += count
        for (a, b, _), count in self.trigram.items():
            self.two_history[a, b] += count
        self.mass = sum(self.unigram.values()) + 0.1 * (len(vocabulary) + 3)

    def state(self):
        return (self.unigram, {" ".join(key): count for key, count in self.bigram.items()},
                {" ".join(key): count for key, count in self.trigram.items()})

    def key(self, word):
        return word if word in self.vocabulary or word in ("<s>", "</s>") else "<unk>"

    def unigram_prob(self, word):
        return (self.unigram[self.key(word)] + 0.1) / self.mass

    def prob(self, a, b, c, order=3):
        a, b, c = map(self.key, (a, b, c))
        p = self.unigram_prob(c)
        n = self.one_history[b]
        p = (self.bigram[b,c] + 12 * p) / (n + 12)
        if order == 2:
            return p
        n = self.two_history[a,b]
        return (self.trigram[a,b,c] + 8 * p) / (n + 8)

    def local_gain(self, word, left, right, order=3):
        """Compare transition probabilities to unigrams, including right context."""
        a, b = (["<s>", "<s>"] + left)[-2:]
        tail = (right + ["</s>"])[:2]
        context = [a, b, word, *tail]
        return sum(log(self.prob(x,y,z,order) / self.unigram_prob(z))
                   for x,y,z in windows(context, 3))
