// Vitest test environment setup for jsdom and Node 22+
import { vi } from 'vitest'

// Ensure localStorage is available and fully functional in Node 22+ / jsdom
class LocalStorageMock {
  constructor() {
    this.store = {}
  }
  clear() {
    this.store = {}
  }
  getItem(key) {
    return this.store[key] !== undefined ? this.store[key] : null
  }
  setItem(key, value) {
    this.store[key] = String(value)
  }
  removeItem(key) {
    delete this.store[key]
  }
  get length() {
    return Object.keys(this.store).length
  }
  key(index) {
    return Object.keys(this.store)[index] || null
  }
}

const storage = new LocalStorageMock()
Object.defineProperty(globalThis, 'localStorage', {
  value: storage,
  writable: true,
  configurable: true,
})

if (typeof window !== 'undefined') {
  Object.defineProperty(window, 'localStorage', {
    value: storage,
    writable: true,
    configurable: true,
  })
}
