// Posts real HID-level keyboard and mouse events for GUI acceptance of a test window.
import CoreGraphics
import Foundation

func post(_ event: CGEvent?) { event?.post(tap: .cghidEventTap) }
func pause(_ ms: Double) { usleep(useconds_t(ms * 1000)) }
let source = CGEventSource(stateID: .hidSystemState)
var args = Array(CommandLine.arguments.dropFirst())
func next() -> String { return args.removeFirst() }
func num() -> Double { return Double(next())! }
func mouse(_ type: CGEventType, _ x: Double, _ y: Double, _ button: CGMouseButton = .left) {
    post(CGEvent(mouseEventSource: source, mouseType: type, mouseCursorPosition: CGPoint(x: x, y: y), mouseButton: button))
}
while !args.isEmpty {
    switch next() {
    case "sleep": pause(num())
    case "keydown": post(CGEvent(keyboardEventSource: source, virtualKey: CGKeyCode(num()), keyDown: true))
    case "keyup": post(CGEvent(keyboardEventSource: source, virtualKey: CGKeyCode(num()), keyDown: false))
    case "key":
        let code = CGKeyCode(num()); let hold = num()
        post(CGEvent(keyboardEventSource: source, virtualKey: code, keyDown: true)); pause(hold)
        post(CGEvent(keyboardEventSource: source, virtualKey: code, keyDown: false))
    case "move": let x = num(), y = num(); mouse(.mouseMoved, x, y)
    case "down": let x = num(), y = num(); mouse(.leftMouseDown, x, y)
    case "drag": let x = num(), y = num(); mouse(.leftMouseDragged, x, y)
    case "up": let x = num(), y = num(); mouse(.leftMouseUp, x, y)
    case "rdown": let x = num(), y = num(); mouse(.rightMouseDown, x, y, .right)
    case "rup": let x = num(), y = num(); mouse(.rightMouseUp, x, y, .right)
    case "click":
        let x = num(), y = num(), hold = num()
        mouse(.mouseMoved, x, y); pause(60); mouse(.leftMouseDown, x, y); pause(hold); mouse(.leftMouseUp, x, y)
    case "scroll":
        let lines = Int32(num())
        post(CGEvent(scrollWheelEvent2Source: source, units: .line, wheelCount: 1, wheel1: lines, wheel2: 0, wheel3: 0))
    default: fputs("unknown command\n", stderr); exit(2)
    }
}
