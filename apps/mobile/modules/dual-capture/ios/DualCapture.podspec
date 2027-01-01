Pod::Spec.new do |s|
  s.name           = 'DualCapture'
  s.version        = '0.1.0'
  s.summary        = 'CoTraining front and back camera capture (ADR-0004)'
  s.description    = 'Local Expo module: simultaneous or sequential front and back photo capture into the app cache'
  s.license        = 'UNLICENSED'
  s.author         = 'DSG-IT'
  s.homepage       = 'https://docs.expo.dev/modules/'
  s.platforms      = {
    :ios => '16.4'
  }
  s.swift_version  = '5.9'
  s.source         = { git: '' }
  s.static_framework = true

  s.dependency 'ExpoModulesCore'
  s.frameworks = 'AVFoundation'

  s.source_files = "**/*.{h,m,swift}"
  s.pod_target_xcconfig = {
    'DEFINES_MODULE' => 'YES',
    'SWIFT_COMPILATION_MODE' => 'wholemodule'
  }
end
