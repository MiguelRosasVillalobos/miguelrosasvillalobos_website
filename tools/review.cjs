// Optional responsive regression suite for a local checkout. Start the local server first.
const { chromium } = require('playwright')
const { strict: assert } = require('node:assert')
const fs = require('node:fs')
const origin = 'http://127.0.0.1:1313'

async function review() {
  const urls = [...fs.readFileSync('public/sitemap.xml', 'utf8').matchAll(/<loc>([^<]+)<\/loc>/g)]
    .map(match => new URL(match[1]).pathname)
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM || 'chromium'})
  try {
    for (const [width,height] of [[1440,900],[820,1180],[390,844],[320,700]]) {
      const page = await browser.newPage({ viewport: {width,height}, reducedMotion: 'reduce' })
      const errors = []
      page.on('pageerror', error => errors.push(error.message))
      page.on('response', response => { if(response.status() >= 400) errors.push(response.url()) })
      await page.route('**/*', route => {
        if (new URL(route.request().url()).origin === origin) return route.continue()
        return route.abort()
      })
      fs.mkdirSync('review/'+width, {recursive:true})
      for (const path of urls) {
        await page.goto(origin + path)
        await page.evaluate(async () => {
          await document.fonts.ready
          await Promise.all([...document.images].map(img => { img.loading='eager'; return img.decode() }))
        })
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), width+' '+path)
        const file = 'review/'+width+'/'+(path.slice(1,-1).replaceAll('/','-') || 'home')
        await page.screenshot({ path:file+'.png', fullPage:true })
        if (path === '/' || path === '/es/') {
          await page.screenshot({ path:file+'-viewport.png' })
          const video = page.locator('.stage video:visible')
          assert(await video.evaluate(v => v.paused))
          for (let i=0; i<await page.locator('.stage video').count(); i++) {
            await page.click('#play')
            await page.waitForFunction(() => document.querySelector('.stage video:not([hidden])').currentTime>0)
            await page.click('#play')
            await page.click('#next')
          }
          if (width<961) {
            await page.click('#menu')
            assert(await page.locator('nav').isVisible())
            await page.keyboard.press('Escape')
            assert(!await page.locator('nav').isVisible())
          }
        }
        if (await page.locator('#metric').count()) {
          await page.selectOption('#metric','1')
          assert(await page.locator('.plot').nth(1).isVisible())
        }
        if (await page.locator('.filters').count()) {
          await page.click('[data-filter=DEM]')
          assert.equal(await page.locator('.study[data-method=SPH]:visible').count(),0)
          assert(await page.locator('.study:visible').count())
        }
        if (await page.locator('figure video').count() && width===1440) {
          await page.locator('figure video').evaluate(async v => { await v.play(); v.pause() })
        }
        const alt = page.locator('.language a:not([aria-current])')
        const target = await alt.getAttribute('href')
        await alt.click()
        await page.waitForURL(origin+target)
        assert.deepEqual(errors,[])
      }
      await page.close()
    }
  } finally { await browser.close() }
}
review().catch(e=>{console.error(e);process.exitCode=1})
