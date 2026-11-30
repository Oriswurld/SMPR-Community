/* SMPR - keep arrows and symbols as plain text on iPhone.
   iOS turns characters like ↗ ✳ ▶ ♥ into colour emoji. Adding the "text style" marker (U+FE0E)
   after them makes them follow your CSS colours. Works for text added later (notifications) too. */
   (() => {
    const RE = /([↗↘↖↙↔↕✳✉▶◀♥♠♣♦♟✔✖✏])(?![︎️])/g;
    const SKIP = new Set(['SCRIPT', 'STYLE', 'TEXTAREA', 'INPUT', 'NOSCRIPT', 'CODE', 'PRE']);

    function fix(root) {
        const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
            acceptNode(n) {
                if (!n.nodeValue || !RE.test(n.nodeValue)) { RE.lastIndex = 0; return NodeFilter.FILTER_REJECT; }
                RE.lastIndex = 0;
                return n.parentNode && SKIP.has(n.parentNode.nodeName) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
            }
        });
        const nodes = [];
        while (walker.nextNode()) nodes.push(walker.currentNode);
        nodes.forEach((n) => { n.nodeValue = n.nodeValue.replace(RE, '$1︎'); });
    }

    function start() {
        fix(document.body);
        new MutationObserver((muts) => {
            muts.forEach((m) => m.addedNodes.forEach((n) => {
                if (n.nodeType === 1) fix(n);
                else if (n.nodeType === 3 && n.parentNode) fix(n.parentNode);
            }));
        }).observe(document.body, { childList: true, subtree: true });
    }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();