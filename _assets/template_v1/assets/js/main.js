"use strict";

/* ======= Header animation ======= */   
const header = document.getElementById('header');  

window.onload=function() 
{   
    headerAnimation(); 

};

window.onresize=function() 
{   
    headerAnimation(); 

}; 

window.onscroll=function() 
{ 
    headerAnimation(); 

}; 
    

function headerAnimation () {

    var scrollTop = window.scrollY;
	
	if ( scrollTop > 100 ) {	    
	    header.classList.add('header-shrink');    
	    	    
	} else {
	    header.classList.remove('header-shrink');
	}

};

/* ===== Sponsor links jump, never glide (Marek 2026-09-21) ===== */
/* "Sponsor" buttons and nav links (#sponsor on home pages, #sponsors on event pages) used to start a smooth scroll
   while the lead form's "Email us" panel was animating open and lazy images were still arriving above: the page
   grew under the glide and it sometimes stopped half way. They now teleport: the panel opens without its
   transition, the page jumps in the same tick, and the landing is re-checked once shortly after and once on load
   unless the visitor has touched the page. Every other anchor keeps its smooth scroll. Never throws. */
(function () {
	try {
		var target = document.getElementById('sponsor') || document.getElementById('sponsors');
		if (!target) return;
		var hash = '#' + target.id;
		var touched = false;
		['wheel', 'touchmove', 'keydown', 'pointerdown'].forEach(function (t) {
			window.addEventListener(t, function () { touched = true; }, { passive: true, capture: true });
		});

		function openLeadPanel() {
			var panel = document.getElementById('lead-panel');
			if (!panel || typeof window.leadOpen !== 'function') return;
			var was = panel.style.transition;
			panel.style.transition = 'none';
			window.leadOpen();
			void panel.offsetHeight;                                 // apply the open state before the transition returns
			panel.style.transition = was;
		}
		function land() {
			var margin = parseFloat(getComputedStyle(target).scrollMarginTop);
			var offset = margin > 0 ? margin : 69;                   // 69 = header height, same as the .scrollto handler
			var y = Math.max(0, Math.round(target.getBoundingClientRect().top + window.pageYOffset - offset));
			if (Math.abs(window.pageYOffset - y) > 1) window.scrollTo({ top: y, left: 0, behavior: 'instant' });
		}
		/* the page above can still grow after the jump (late pictures, ambassador cards evening out their heights) and push the form down:
		   stay on the section until the visitor touches the page, 10 seconds at most (2026-12-23) */
		function stay() {
			if (!window.ResizeObserver) { setTimeout(function () { if (!touched) land(); }, 300); return; }
			var watch = new ResizeObserver(function () { if (touched) watch.disconnect(); else land(); });
			watch.observe(document.body);
			setTimeout(function () { watch.disconnect(); }, 10000);
		}
		function sponsorJump() {
			openLeadPanel();
			land();
			touched = false;
			stay();
		}
		function closeMenu() {
			if (typeof closeMobileNav === 'function') return closeMobileNav();
			var nav = document.getElementById('navigation');
			if (nav && nav.classList.contains('show')) nav.classList.remove('show');
		}

		document.querySelectorAll('a[href="' + hash + '"]').forEach(function (a) {
			a.addEventListener('click', function (e) {
				e.preventDefault();
				e.stopImmediatePropagation();                        // not the smooth .scrollto handler, not the animated leadOpen
				if (history.pushState) history.pushState(null, '', hash);
				sponsorJump();
				closeMenu();
			}, true);
		});

		// arriving with the hash (talk page hero button -> ./#sponsors, navbar from a subpage, a shared link)
		if (location.hash === hash) {
			var arrive = function () { if (!touched) { openLeadPanel(); land(); stay(); } };
			if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', arrive); else arrive();
			window.addEventListener('load', arrive);
		}
	} catch (e) {}
})();


/* ===== Smooth scrolling ====== */
/*  Note: You need to include smoothscroll.min.js (smooth scroll behavior polyfill) on the page to cover some browsers */
/* Ref: https://github.com/iamdustan/smoothscroll */


let scrollLinks = document.querySelectorAll('.scrollto');
const pageNavWrapper = document.getElementById('navigation');

scrollLinks.forEach((scrollLink) => {

	scrollLink.addEventListener('click', (e) => {
		
		e.preventDefault();

		let element = document.querySelector(scrollLink.getAttribute("href"));
		
		const yOffset = 69; //page .header height
		
		//console.log(yOffset);
		
		const y = element.getBoundingClientRect().top + window.pageYOffset - yOffset;
		
		window.scrollTo({top: y, behavior: 'smooth'});
		history.pushState(null, null, scrollLink.getAttribute("href"));
		
		
		//Collapse mobile menu after clicking
		closeMobileNav();

		
    });
	
});
    

/* ===== Mobile menu ===== */
/* Collapse the open hamburger menu. Used by the .scrollto handler above and by a delegated
   handler below, so plain nav-link anchors (sreday home, all event pages) close it too. */
function closeMobileNav() {
	if (!pageNavWrapper || !pageNavWrapper.classList.contains('show')) return;
	if (window.bootstrap && bootstrap.Collapse) {
		bootstrap.Collapse.getOrCreateInstance(pageNavWrapper, { toggle: false }).hide();
	} else {
		pageNavWrapper.classList.remove('show');
	}
}
if (pageNavWrapper) {
	pageNavWrapper.addEventListener('click', (e) => { if (e.target.closest('a')) closeMobileNav(); });
	document.querySelectorAll('#header .navbar-btn a').forEach((a) => a.addEventListener('click', closeMobileNav));   // Tickets / Buy / Sponsor stand beside the menu
}

/* ===== Navbar glow ===== */
// A soft vertical flare behind the glassy navbar that follows the mouse (styles: "NAVBAR GLOW" in the css).
// Desktop pointers only; the beam eases towards the cursor so it trails a little. Never throws.
(function () {
	try {
		var bar = document.getElementById('header') || document.querySelector('.navbar.fixed-top');
		if (!bar || !window.matchMedia || !window.requestAnimationFrame) return;
		if (!window.matchMedia('(hover: hover) and (pointer: fine)').matches) return;
		var still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
		var wrap = document.createElement('div'), beam = document.createElement('i');
		wrap.className = 'nav-glow'; wrap.setAttribute('aria-hidden', 'true'); wrap.appendChild(beam);
		bar.insertBefore(wrap, bar.firstChild);
		var x = null, target = 0, raf = 0;
		function frame() {
			raf = 0;
			x += (target - x) * 0.16;
			if (Math.abs(target - x) < 0.4) x = target;
			beam.style.transform = 'translate3d(' + x.toFixed(1) + 'px,0,0)';
			if (x !== target) raf = window.requestAnimationFrame(frame);
		}
		bar.addEventListener('mousemove', function (e) {
			target = e.clientX - bar.getBoundingClientRect().left;
			if (x === null || still) x = target;
			wrap.classList.add('on');
			if (!raf) raf = window.requestAnimationFrame(frame);
		});
		bar.addEventListener('mouseleave', function () { wrap.classList.remove('on'); });
	} catch (e) {}
})();

/* ===== Venue photos: shards lean towards the cursor (no zoom) - desktop mouse only, off for reduced motion ===== */
/* same feel as the home page shards; the scroll-in animation uses translate/scale so transform is free for the tilt */
(function venueTilt() {
	try {
		if (!matchMedia('(hover: hover) and (pointer: fine)').matches || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
		var SEL = '.venue-v2 .figures-holder .figure', MAX = 1;
		var active = null, st = null, raf = 0;
		function frame() {
			raf = 0;
			if (!st) return;
			st.rx += (st.tx - st.rx) * .14; st.ry += (st.ty - st.ry) * .14;
			st.card.style.transform = 'perspective(900px) rotateX(' + st.rx.toFixed(3) + 'deg) rotateY(' + st.ry.toFixed(3) + 'deg)';
			if (Math.abs(st.tx - st.rx) + Math.abs(st.ty - st.ry) > .005) raf = requestAnimationFrame(frame);
			else if (!st.on) { st.card.style.transform = ''; st = null; }
		}
		function kick() { if (!raf) raf = requestAnimationFrame(frame); }
		function release() { if (st) { st.on = false; st.tx = st.ty = 0; kick(); } active = null; }
		document.addEventListener('pointermove', function (e) {
			if (e.pointerType !== 'mouse') return;
			var card = e.target.closest ? e.target.closest(SEL) : null;
			if (card !== active) {
				release();
				active = card;
				if (card) st = { card: card, rx: 0, ry: 0, tx: 0, ty: 0, on: true };
			}
			if (!st || !active) return;
			var r = active.getBoundingClientRect();
			var m = Math.min(3, MAX * Math.max(1, 600 / r.width));   /* narrow shards lean further, like the home cards */
			st.tx = -((e.clientY - r.top) / r.height - .5) * m * 2;
			st.ty = ((e.clientX - r.left) / r.width - .5) * m * 2;
			kick();
		}, { passive: true });
		document.documentElement.addEventListener('pointerleave', release);
	} catch (e) {}
})();

/* ===== Gumshoe SrollSpy ===== */
/* Ref: https://github.com/cferdinandi/gumshoe  */
// Get the sticky header


// Initialize Gumshoe
// Only where the menu points at a section of this page: with nothing to watch (talk pages, /host/, ...) the
// plugin threw "Cannot read properties of undefined (reading 'content')" on every scroll.
var spy = [].some.call(document.querySelectorAll('#navigation a'), function (a) {
	try { return a.hash.length > 1 && document.getElementById(decodeURIComponent(a.hash.substr(1))); } catch (e) { return false; }
}) ? new Gumshoe('#navigation a, #header .navbar-btn a', {   // with the button's section too: nothing in the menu is lit while it is on screen
	offset: 101 // sections land 69 to 100 px from the top (the menu bar is 69 high): the clicked item must be the lit one, not the one before it
}) : null;

