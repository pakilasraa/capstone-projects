(function () {
  "use strict";
  var keys = [
    "valexdarktheme",
    "valexrtl",
    "valexlayout",
    "primaryRGB",
    "primaryRGB1",
    "bodyBgRGB",
    "darkBgRGB",
    "valexnavstyles",
    "valexverticalstyles",
    "valexclassic",
    "valexmodern",
    "valexboxed",
    "valexheaderfixed",
    "valexheaderscrollable",
    "valexmenufixed",
    "valexmenuscrollable",
    "valexMenu",
    "valexHeader",
    "bgimg",
    "loaderEnable",
  ];
  keys.forEach(function (key) {
    try {
      localStorage.removeItem(key);
    } catch (error) {
      /* Private browsing can block storage. The navy stylesheet still applies. */
    }
  });
  document.documentElement.setAttribute("loader", "disable");
  document.documentElement.classList.remove("dark");
  document.documentElement.classList.add("light");
  document.documentElement.setAttribute("data-nav-layout", "vertical");
  document.documentElement.setAttribute("data-menu-styles", "dark");
  document.documentElement.setAttribute("data-header-styles", "light");
  document.documentElement.style.setProperty("--primary", "20 45 78");
  document.documentElement.style.setProperty("--primary-rgb", "20, 45, 78");
})();
