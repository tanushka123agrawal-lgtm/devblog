import assert from "node:assert/strict";
import test from "node:test";
import { articles, categories, filterArticles } from "../public/articles.js";

test("All returns every article without exposing the original array", () => {
  assert.deepEqual(filterArticles("All"), articles);
  assert.notEqual(filterArticles("All"), articles);
});
test("Each published category selects exactly its articles", () => {
  for (const category of categories.slice(1)) {
    const posts = filterArticles(category);
    assert.equal(posts.length, 2);
    assert(posts.every(post => post.category === category));
  }
});
test("Unknown filter has no articles", () => assert.deepEqual(filterArticles("Unknown"), []));
test("Each article has a distinct title, and description and text", () => {
  assert.equal(new Set(articles.map(post => post.title)).size, articles.length);
  assert(articles.every(post => post.summary && post.body.length));
});
