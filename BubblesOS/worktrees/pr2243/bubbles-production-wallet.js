(function () {
  "use strict";

  const title = document.getElementById(
    "bubblesWalletTitle"
  );

  if (!title) return;

  const wallet = title.closest("section");
  if (!wallet) return;

  if (document.getElementById(
    "infinityProductionWallet"
  )) return;

  const panel = document.createElement("section");
  panel.id = "infinityProductionWallet";
  panel.className = "bubbles-wallet";

  panel.innerHTML = `
    <div class="bubbles-wallet-head">
      <h2>Infinity Production</h2>
      <button type="button" id="productionRefresh">
        Refresh
      </button>
    </div>

    <p>www-infinity4</p>

    <div class="bubbles-wallet-balances">
      <span class="bubbles-wallet-asset">
        <small>GITs · recorded subtotal</small>
        <strong id="productionGits">—</strong>
      </span>

      <span class="bubbles-wallet-asset">
        <small>Bubble Bits</small>
        <strong id="productionBits">—</strong>
      </span>
    </div>

    <p id="productionStatus" role="status">
      Reading production ledger...
    </p>

    <small>
      Recorded production units.
      Separate from personal wallet balances.
    </small>
  `;

  wallet.insertAdjacentElement("beforebegin", panel);

  const status = document.getElementById(
    "productionStatus"
  );

  async function refresh() {
    try {
      const res = await fetch(
        "/bubbles-wallet.json",
        { cache: "no-store" }
      );

      if (!res.ok) throw Error("Unavailable");

      const data = await res.json();

      if (
        data.owner !== "www-infinity4" ||
        !Number.isSafeInteger(data.gits) ||
        data.gits < 0
      ) throw Error("Invalid wallet");

      document.getElementById(
        "productionGits"
      ).textContent = data.gits.toLocaleString();

      document.getElementById(
        "productionBits"
      ).textContent = "See personal wallet";

      status.textContent =
        "Published ledger snapshot. " +
        "Platform-wide collection pending.";

    } catch {
      status.textContent =
        "Production ledger unavailable.";
    }
  }

  document.getElementById(
    "productionRefresh"
  ).addEventListener("click", refresh);

  refresh();
  setInterval(() => {
    if (document.visibilityState === "visible")
      refresh();
  }, 15000);
  document.addEventListener(
    "visibilitychange", () => {
      if (document.visibilityState === "visible")
        refresh();
    }
  );
})();
