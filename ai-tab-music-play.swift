import AVFoundation
import Darwin
import Foundation

func onLAN() -> Bool {
    var ifaddr: UnsafeMutablePointer<ifaddrs>?
    guard getifaddrs(&ifaddr) == 0, let first = ifaddr else {
        return false
    }
    defer { freeifaddrs(first) }
    var cursor: UnsafeMutablePointer<ifaddrs>? = first
    while let iface = cursor {
        let flags = Int32(iface.pointee.ifa_flags)
        let name = String(cString: iface.pointee.ifa_name)
        if (flags & IFF_UP) != 0,
           (flags & IFF_LOOPBACK) == 0,
           name.hasPrefix("en"),
           let addr = iface.pointee.ifa_addr,
           addr.pointee.sa_family == sa_family_t(AF_INET) {
            let sin = UnsafeRawPointer(addr).assumingMemoryBound(to: sockaddr_in.self).pointee
            let host = UInt32(bigEndian: sin.sin_addr.s_addr)
            if (host & 0xFFFF0000) == 0xA9FE0000 {
                cursor = iface.pointee.ifa_next
                continue
            }
            return true
        }
        cursor = iface.pointee.ifa_next
    }
    return false
}

final class Rotator: NSObject, AVAudioPlayerDelegate {
    let regulars: [URL]
    let specials: [URL]
    let rares: [URL]
    let lanRares: [URL]
    let catalog: [URL]
    let volume: Float
    let chance: Int
    let rareChance: Int
    let lanChance: Int
    let nowPlaying: URL
    let introduceFlag: URL
    let nextRequest: URL
    var bag: [URL] = []
    var introQueue: [URL]
    var forceRegular = false
    var currentWasIntro = false
    var lastPlayed: URL?
    var pendingRequest: URL?
    var player: AVAudioPlayer?
    var failures = 0

    init(regulars: [URL], specials: [URL], rares: [URL], lanRares: [URL], volume: Float, chance: Int, rareChance: Int, lanChance: Int, introduce: String?) {
        self.regulars = regulars
        self.specials = specials
        self.rares = rares
        self.lanRares = lanRares
        let all = regulars + specials + rares + lanRares
        self.catalog = all
        self.volume = volume
        self.chance = min(100, max(0, chance))
        self.rareChance = min(100, max(0, rareChance))
        self.lanChance = min(100, max(0, lanChance))
        if let introduce, !introduce.isEmpty {
            introQueue = all.filter { songTitle($0).caseInsensitiveCompare(introduce) == .orderedSame }
        } else if introduce != nil {
            introQueue = specials + rares + lanRares
        } else {
            introQueue = []
        }
        nowPlaying = supportURL(name: "now-playing", env: "AITAB_NOW_PLAYING")
        introduceFlag = supportURL(name: "introduce-special", env: "AITAB_INTRODUCE")
        nextRequest = supportURL(name: "play-next", env: "AITAB_PLAY_NEXT")
        super.init()
    }

    func start() -> Bool {
        // A fresh player opens on the special only for the one-time intro.
        // Later launches begin on a regular song; the 10 percent roll happens
        // when a song ends.
        if introQueue.isEmpty {
            forceRegular = true
            try? FileManager.default.removeItem(at: introduceFlag)
        }
        return playNext(skipping: [])
    }

    func nextRegular(skipping failed: Set<URL>) -> URL? {
        let available = regulars.filter { !failed.contains($0) }
        guard !available.isEmpty else { return nil }
        if bag.isEmpty {
            bag = available.shuffled()
        }
        bag.removeAll { failed.contains($0) }
        if bag.isEmpty {
            return nil
        }
        if bag.count > 1, bag[0] == lastPlayed {
            bag.append(bag.removeFirst())
        }
        return bag.removeFirst()
    }

    func requestLines() -> [String] {
        guard let raw = try? String(contentsOf: nextRequest, encoding: .utf8) else {
            return []
        }
        return raw.split(whereSeparator: { $0.isNewline }).compactMap { line in
            let title = String(line).trimmingCharacters(in: .whitespaces)
            return title.isEmpty ? nil : title
        }
    }

    func dropFirstLine(matching title: String) {
        let lines = requestLines()
        guard let first = lines.first, first.caseInsensitiveCompare(title) == .orderedSame else {
            return
        }
        let rest = lines.dropFirst()
        if rest.isEmpty {
            try? FileManager.default.removeItem(at: nextRequest)
            return
        }
        let body = rest.joined(separator: "\n") + "\n"
        try? body.write(to: nextRequest, atomically: true, encoding: .utf8)
    }

    func matches(title: String, in pool: [URL]) -> [URL] {
        let exact = pool.filter { songTitle($0).caseInsensitiveCompare(title) == .orderedSame }
        if !exact.isEmpty {
            return exact
        }
        return pool.filter { songTitle($0).range(of: title, options: .caseInsensitive) != nil }
    }

    func requestedSong(skipping failed: Set<URL>) -> URL? {
        while let title = requestLines().first {
            let found = matches(title: title, in: catalog)
            if found.count == 1, let url = found.first, !failed.contains(url) {
                if lanRares.contains(url), !onLAN() {
                    dropFirstLine(matching: title)
                    pendingRequest = nil
                    fputs("play-next skipped off LAN: \(title)\n", stderr)
                    continue
                }
                pendingRequest = url
                return url
            }
            dropFirstLine(matching: title)
            pendingRequest = nil
            fputs("play-next skipped: \(title)\n", stderr)
        }
        return nil
    }

    func finishRequest(_ url: URL) {
        guard url == pendingRequest else { return }
        pendingRequest = nil
        if regulars.contains(url) {
            bag.removeAll { $0 == url }
        }
        forceRegular = false
        guard let filed = requestLines().first else { return }
        let found = matches(title: filed, in: catalog)
        if found.count == 1, found[0] == url {
            dropFirstLine(matching: filed)
        }
    }

    func choose(skipping failed: Set<URL>) -> (URL, Bool)? {
        if !introQueue.isEmpty {
            let url = introQueue.removeFirst()
            if failed.contains(url) || (lanRares.contains(url) && !onLAN()) {
                return choose(skipping: failed)
            }
            if regulars.contains(url) {
                bag = regulars.filter { $0 != url && !failed.contains($0) }.shuffled()
            }
            return (url, true)
        }
        // Queued titles play in order, ahead of the rare and special rolls.
        if let url = requestedSong(skipping: failed) {
            return (url, false)
        }
        if forceRegular {
            forceRegular = false
            if let url = nextRegular(skipping: failed) {
                return (url, false)
            }
        }
        // LAN rare 1 in 100 when an en* IPv4 is up, then Royal 1 in 100, then specials 1 in 10.
        // A song never follows itself.
        if onLAN(), Int.random(in: 0..<100) < lanChance, let url = pick(lanRares, skipping: failed) {
            return (url, false)
        }
        if Int.random(in: 0..<100) < rareChance, let url = pick(rares, skipping: failed) {
            return (url, false)
        }
        if Int.random(in: 0..<100) < chance, let url = pick(specials, skipping: failed) {
            return (url, false)
        }
        if let url = nextRegular(skipping: failed) {
            return (url, false)
        }
        if let url = pick(specials, skipping: failed) ?? pick(rares, skipping: failed) ?? (onLAN() ? pick(lanRares, skipping: failed) : nil) {
            return (url, false)
        }
        return nil
    }

    func pick(_ pool: [URL], skipping failed: Set<URL>) -> URL? {
        pool.filter { !failed.contains($0) && $0 != lastPlayed }.randomElement()
    }

    func play(url: URL, intro: Bool) -> Bool {
        do {
            let next = try AVAudioPlayer(contentsOf: url)
            next.delegate = self
            next.volume = volume
            next.numberOfLoops = 0
            next.prepareToPlay()
            player = next
            if next.play() {
                currentWasIntro = intro
                lastPlayed = url
                finishRequest(url)
                let title = songTitle(url)
                try? FileManager.default.createDirectory(
                    at: nowPlaying.deletingLastPathComponent(),
                    withIntermediateDirectories: true
                )
                try? title.data(using: .utf8)?.write(to: nowPlaying)
                fputs("now \(title)\n", stderr)
                failures = 0
                return true
            }
        } catch {
            fputs("playback error: \(error)\n", stderr)
        }
        return false
    }

    func playNext(skipping failed: Set<URL>) -> Bool {
        guard let (url, intro) = choose(skipping: failed) else { return false }
        if play(url: url, intro: intro) {
            return true
        }
        var nextFailed = failed
        nextFailed.insert(url)
        if nextFailed.count >= catalog.count {
            return false
        }
        return playNext(skipping: nextFailed)
    }

    func audioPlayerDidFinishPlaying(_ player: AVAudioPlayer, successfully flag: Bool) {
        if currentWasIntro && introQueue.isEmpty {
            forceRegular = true
            try? FileManager.default.removeItem(at: introduceFlag)
            currentWasIntro = false
        }
        if !playNext(skipping: []) {
            fputs("rotation failed\n", stderr)
            exit(1)
        }
    }
}

var raw = Array(CommandLine.arguments.dropFirst())
if raw.isEmpty {
    fputs("usage: ai-tab-music-play [--chance N] [--rare-chance N] [--lan-chance N] [--introduce [TITLE]] REGULAR... [--special SPECIAL...] [--rare RARE...] [--lan-rare LAN...] [VOLUME]\n", stderr)
    exit(64)
}

var volume: Float = 0.28
if raw.count >= 2, let parsed = Float(raw[raw.count - 1]), parsed <= 1 {
    volume = min(1, max(0, parsed))
    raw.removeLast()
}

func songTitle(_ url: URL) -> String {
    url.deletingPathExtension().lastPathComponent
        .replacingOccurrences(of: " Background", with: "")
}

func supportURL(name: String, env: String) -> URL {
    if let override = ProcessInfo.processInfo.environment[env], !override.isEmpty {
        return URL(fileURLWithPath: override)
    }
    let home = FileManager.default.homeDirectoryForCurrentUser
    return home.appendingPathComponent("Library/Application Support/AITabMusic/" + name)
}

func intValue(after index: Int, name: String, fallback: Int) -> Int {
    if index + 1 >= raw.count {
        fputs("missing \(name)\n", stderr)
        exit(64)
    }
    return Int(raw[index + 1]) ?? fallback
}

var chance = 10
var rareChance = 1
var lanChance = 1
var introduce: String? = nil
var regulars: [URL] = []
var specials: [URL] = []
var rares: [URL] = []
var lanRares: [URL] = []
var intoSpecial = false
var intoRare = false
var intoLanRare = false
var index = 0
while index < raw.count {
    let arg = raw[index]
    if arg == "--chance" {
        chance = intValue(after: index, name: "chance", fallback: 10)
        index += 2
        continue
    }
    if arg == "--introduce" {
        let next = index + 1 < raw.count ? raw[index + 1] : nil
        if let next, !next.hasPrefix("-"), !next.hasPrefix("/") {
            introduce = next
            index += 2
        } else {
            introduce = ""
            index += 1
        }
        continue
    }
    if arg == "--rare-chance" {
        rareChance = intValue(after: index, name: "rare chance", fallback: 1)
        index += 2
        continue
    }
    if arg == "--lan-chance" {
        lanChance = intValue(after: index, name: "lan chance", fallback: 1)
        index += 2
        continue
    }
    if arg == "--special" {
        intoSpecial = true
        intoRare = false
        intoLanRare = false
        index += 1
        continue
    }
    if arg == "--rare" {
        intoRare = true
        intoSpecial = false
        intoLanRare = false
        index += 1
        continue
    }
    if arg == "--lan-rare" {
        intoLanRare = true
        intoRare = false
        intoSpecial = false
        index += 1
        continue
    }
    let url = URL(fileURLWithPath: arg)
    if intoLanRare {
        lanRares.append(url)
    } else if intoRare {
        rares.append(url)
    } else if intoSpecial {
        specials.append(url)
    } else {
        regulars.append(url)
    }
    index += 1
}

if regulars.isEmpty && specials.isEmpty && rares.isEmpty && lanRares.isEmpty {
    fputs("no songs\n", stderr)
    exit(64)
}

let rotator = Rotator(
    regulars: regulars,
    specials: specials,
    rares: rares,
    lanRares: lanRares,
    volume: volume,
    chance: chance,
    rareChance: rareChance,
    lanChance: lanChance,
    introduce: introduce
)
if !rotator.start() {
    fputs("could not start playback\n", stderr)
    exit(1)
}
withExtendedLifetime(rotator) {
    RunLoop.current.run()
}
