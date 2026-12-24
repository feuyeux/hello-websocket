#!/usr/bin/env ruby
# frozen_string_literal: true

# Keep the toolchain versions used by CI aligned with the Docker build images and
# with the authoritative JVM pins documented in AGENTS.md. A green Build & Test
# run only proves that CI can build; this check catches drift between the two
# build paths before a dependency bump silently changes one of them.

require "pathname"

ROOT = Pathname.new(File.expand_path("..", __dir__))

def fail_check(message)
  warn "Version pin check failed: #{message}"
  exit 1
end

def text(relative)
  path = ROOT.join(relative)
  fail_check("missing #{relative}") unless path.file?
  path.read
end

def matches(relative, regex)
  text(relative).scan(regex).flatten
end

def expect_all(label, expected, relative, regex)
  values = matches(relative, regex).uniq
  fail_check("#{label}: no version found in #{relative}") if values.empty?
  return if values == [expected]

  fail_check("#{label}: #{relative} pins #{values.join(', ')}; expected #{expected}")
end

def expect_present(label, expected, relative, regex)
  values = matches(relative, regex).uniq
  fail_check("#{label}: no version found in #{relative}") if values.empty?
  return if values.include?(expected)

  fail_check("#{label}: #{relative} does not pin #{expected}")
end

# Go
expect_all("Go build image", "1.26", "docker/Dockerfile.go", /FROM golang:(\d+\.\d+)-alpine/)
expect_all("Go CI", "1.26", ".github/workflows/ws-go.yml", /go-version:\s*"(\d+\.\d+)\.x"/)
expect_all("Go lint CI", "1.26", ".github/workflows/code-quality.yml", /go-version:\s*"(\d+\.\d+)\.x"/)

# Rust
expect_all("Rust build image", "1.97", "docker/Dockerfile.rust", /FROM rust:(\d+\.\d+)-/)
expect_all("Rust CI", "1.97", ".github/workflows/ws-rust.yml", /rust-toolchain@(\d+\.\d+)\.\d+/)
expect_all("Rust lint CI", "1.97", ".github/workflows/code-quality.yml", /rust-toolchain@(\d+\.\d+)\.\d+/)

# Java and Kotlin (the two JVM pins are intentionally different)
expect_all("Java build image", "25", "docker/Dockerfile.java", /FROM maven:[^\s]*-temurin-(\d+)/)
expect_present("Java CI JDK", "25", ".github/workflows/ws-java-kotlin.yml", /java-version:\s*"(\d+)"/)
expect_present("Kotlin CI JDK", "21", ".github/workflows/ws-java-kotlin.yml", /java-version:\s*"(\d+)"/)
expect_present("Java lint JDK", "25", ".github/workflows/code-quality.yml", /java-version:\s*"(\d+)"/)
expect_present("Kotlin lint JDK", "21", ".github/workflows/code-quality.yml", /java-version:\s*"(\d+)"/)
expect_all("Kotlin build Gradle", "8.14", "docker/Dockerfile.kotlin", /FROM gradle:(\d+\.\d+)-jdk/)
expect_all("Kotlin build JDK", "21", "docker/Dockerfile.kotlin", /FROM gradle:\d+\.\d+-jdk(\d+)/)
expect_all(
  "Kotlin wrapper Gradle",
  "8.14",
  "hello-websocket-kotlin/gradle/wrapper/gradle-wrapper.properties",
  /gradle-(\d+\.\d+)-bin\.zip/
)

# Node.js and TypeScript
expect_all("Node.js build image", "24", "docker/Dockerfile.node", /FROM node:(\d+)-alpine/)
expect_all("TypeScript build image", "24", "docker/Dockerfile.ts", /FROM node:(\d+)-alpine/)
expect_all("Node.js/TypeScript CI", "24", ".github/workflows/ws-nodejs-typescript.yml", /node-version:\s*"(\d+)"/)
expect_all("Node.js/TypeScript lint CI", "24", ".github/workflows/code-quality.yml", /node-version:\s*"(\d+)"/)

# Python
expect_all("Python build image", "3.14", "docker/Dockerfile.python", /FROM python:(\d+\.\d+)-/)
expect_all("Python CI", "3.14", ".github/workflows/ws-python.yml", /python-version:\s*"(\d+\.\d+)"/)
expect_all("Python lint CI", "3.14", ".github/workflows/code-quality.yml", /python-version:\s*"(\d+\.\d+)"/)

# C#
expect_all(
  "C# build image",
  "9.0",
  "docker/Dockerfile.csharp",
  %r{FROM mcr\.microsoft\.com/dotnet/sdk:(\d+\.\d+)}
)
expect_all("C# CI", "9.0", ".github/workflows/ws-csharp.yml", /dotnet-version:\s*"(\d+\.\d+)\.x"/)
expect_all("C# lint CI", "9.0", ".github/workflows/code-quality.yml", /dotnet-version:\s*"(\d+\.\d+)\.x"/)

# Dart
expect_all("Dart build image", "3.12.2", "docker/Dockerfile.dart", /FROM dart:(\d+\.\d+\.\d+)/)
expect_all("Dart CI", "3.12.2", ".github/workflows/ws-dart.yml", /sdk:\s*"(\d+\.\d+\.\d+)"/)
expect_all("Dart lint CI", "3.12.2", ".github/workflows/code-quality.yml", /sdk:\s*"(\d+\.\d+\.\d+)"/)

# PHP
expect_all("PHP build image", "8.5", "docker/Dockerfile.php", /FROM php:(\d+\.\d+)-cli/)
expect_all("PHP CI", "8.5", ".github/workflows/ws-php.yml", /php-version:\s*"(\d+\.\d+)"/)
expect_all("PHP lint CI", "8.5", ".github/workflows/code-quality.yml", /php-version:\s*"(\d+\.\d+)"/)

# Swift
expect_all("Swift build image", "6.3", "docker/Dockerfile.swift", /FROM swift:(\d+\.\d+) AS build-base/)
expect_all("Swift CI", "6.3", ".github/workflows/ws-swift.yml", /container:\s*swift:(\d+\.\d+)/)
expect_all("Swift lint CI", "6.3", ".github/workflows/code-quality.yml", /container:\s*swift:(\d+\.\d+)/)

# The JVM pins are also documented, and AGENTS.md must not drift from the Dockerfiles.
agents = text("AGENTS.md")
%w[
  maven:3-eclipse-temurin-25
  eclipse-temurin:25-jre-alpine
  gradle:8.14-jdk21
  eclipse-temurin:21-jre-alpine
].each do |pin|
  fail_check("AGENTS.md must contain the current JVM pin #{pin}") unless agents.include?(pin)
end

puts "Version pins are aligned across Dockerfiles, CI workflows, the Kotlin wrapper, and AGENTS.md."
